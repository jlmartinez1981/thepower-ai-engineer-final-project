#!/usr/bin/env bash
# Despliega el asistente de gastos en AWS: ECR -> ECS/Fargate, con Gemini como unico modelo.
#
# Diferencias con azure/desplegar.sh, y por que:
#   - UNA sola task definition con los DOS contenedores. En una tarea de Fargate los contenedores
#     comparten el espacio de red, asi que el chatbot llama al MCP por localhost y no hace falta
#     service discovery. El MCP escucha en 8001 porque el 8000 ya lo ocupa el chatbot.
#   - El MCP NO publica puerto: solo existe dentro de la tarea. Es el equivalente del ingress
#     interno de Azure, pero gratis.
#   - IP publica directa en la tarea, sin balanceador. Un ALB serian ~18 EUR/mes fijos; aqui el
#     grupo de seguridad deja entrar solo a TU IP, que para una demo sobra.
#   - La imagen se construye en LOCAL: ECR no tiene build en la nube (eso era `az acr build`).
#   - NO escala a cero: Fargate cobra por segundo mientras la tarea corre. Al terminar,
#     `bash aws/apagar.sh` (deja todo creado pero a 0 tareas) o `bash aws/limpiar.sh` (borra todo).
#
# Uso:  aws login --profile thepower  &&  bash aws/desplegar.sh
set -euo pipefail
cd "$(dirname "$0")/.."

# Lee una variable del .env SIN ejecutarlo (las URLs de Postgres llevan & y ? que bash interpretaria)
leer() { grep -E "^$1=" .env | head -1 | cut -d= -f2-; }
PERFIL=$(leer AWS_PROFILE); REGION=$(leer AWS_REGION); CUENTA=$(leer AWS_ACCOUNT_ID); NOMBRE=$(leer AWS_NOMBRE)
DATABASE_URL=$(leer DATABASE_URL); LF_PK=$(leer LANGFUSE_PUBLIC_KEY); LF_SK=$(leer LANGFUSE_SECRET_KEY)
LF_HOST=$(leer LANGFUSE_HOST); GEM_KEY=$(leer GEMINI_API_KEY); GEM_MODELO=$(leer GEMINI_MODEL)
ACCESO=${ACCESO:-$(leer AWS_ACCESO)}  # publico | mi-ip. Se puede forzar: ACCESO=mi-ip bash aws/desplegar.sh
: "${PERFIL:?Falta AWS_PROFILE en el .env}" "${REGION:?Falta AWS_REGION}" "${CUENTA:?Falta AWS_ACCOUNT_ID}"
: "${NOMBRE:?Falta AWS_NOMBRE}" "${DATABASE_URL:?Falta DATABASE_URL}" "${LF_PK:?Falta LANGFUSE_PUBLIC_KEY}"
: "${LF_SK:?Falta LANGFUSE_SECRET_KEY}"
# En AWS Gemini es el UNICO modelo (no hay Ollama en la imagen ni recurso de Azure): sin clave no
# hay agente. config.NECESARIAS lo exige igual cuando CLOUD=aws; aqui se para antes de gastar nada.
: "${GEM_KEY:?Falta GEMINI_API_KEY: con CLOUD=aws es el unico modelo disponible}"

export AWS_PAGER=''
aws_p() { command aws --profile "$PERFIL" --region "$REGION" "$@"; }

REPO_CHAT="$NOMBRE-chatbot"; REPO_MCP="$NOMBRE-mcp"
REGISTRO="$CUENTA.dkr.ecr.$REGION.amazonaws.com"
VERSION=$(date +%Y%m%d%H%M)
CLUSTER="$NOMBRE"; SERVICIO="$NOMBRE-api"; TAREA="$NOMBRE-tarea"
ROL="$NOMBRE-execution"; SECRETO="$NOMBRE/claves"; LOGS="/gastos/$NOMBRE"

echo "== 0. Identidad: que no se cree nada en la cuenta equivocada"
ACTUAL=$(aws_p sts get-caller-identity --query Account --output text)
[ "$ACTUAL" = "$CUENTA" ] || { echo "STOP: estas en la cuenta $ACTUAL y el .env dice $CUENTA" >&2; exit 1; }
echo "   cuenta $ACTUAL · region $REGION · prefijo $NOMBRE"

echo "== 1. Repositorios de imagenes (ECR)"
for r in "$REPO_CHAT" "$REPO_MCP"; do
  aws_p ecr describe-repositories --repository-names "$r" >/dev/null 2>&1 ||
    aws_p ecr create-repository --repository-name "$r" --image-scanning-configuration scanOnPush=true \
      --tags Key=Proyecto,Value="$NOMBRE" >/dev/null
done
aws_p ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRO" >/dev/null

echo "== 2. Construir y subir las dos imagenes (la del agente lleva torch: la primera vez tarda)"
# --platform: Fargate corre linux/amd64. Explicito, para que no sorprenda en un portatil ARM.
docker build --platform linux/amd64 -t "$REGISTRO/$REPO_MCP:$VERSION" mcp/
docker build --platform linux/amd64 -t "$REGISTRO/$REPO_CHAT:$VERSION" agente/
docker push "$REGISTRO/$REPO_MCP:$VERSION"
docker push "$REGISTRO/$REPO_CHAT:$VERSION"

echo "== 3. Las claves, en Secrets Manager (un solo secreto con un JSON dentro)"
# ECS sabe sacar UNA clave de dentro del JSON con la sintaxis arn:...:clave:: , asi que un unico
# secreto cubre las cuatro. Las claves NUNCA entran en la imagen ni en la task definition.
CLAVES=$(python3 -c '
import json, sys
print(json.dumps(dict(zip(["DATABASE_URL","LANGFUSE_PUBLIC_KEY","LANGFUSE_SECRET_KEY","GEMINI_API_KEY"], sys.argv[1:]))))
' "$DATABASE_URL" "$LF_PK" "$LF_SK" "$GEM_KEY")
if aws_p secretsmanager describe-secret --secret-id "$SECRETO" >/dev/null 2>&1; then
  aws_p secretsmanager put-secret-value --secret-id "$SECRETO" --secret-string "$CLAVES" >/dev/null
else
  aws_p secretsmanager create-secret --name "$SECRETO" --secret-string "$CLAVES" \
    --tags Key=Proyecto,Value="$NOMBRE" >/dev/null
fi
SECRETO_ARN=$(aws_p secretsmanager describe-secret --secret-id "$SECRETO" --query ARN --output text)

echo "== 4. Grupo de logs (7 dias: es una demo, no hace falta pagar retencion)"
aws_p logs create-log-group --log-group-name "$LOGS" 2>/dev/null || true
aws_p logs put-retention-policy --log-group-name "$LOGS" --retention-in-days 7

echo "== 5. Rol de ejecucion: lo usa ECS para bajar la imagen y leer el secreto, no la aplicacion"
CONFIANZA='{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ecs-tasks.amazonaws.com"},"Action":"sts:AssumeRole"}]}'
aws_p iam get-role --role-name "$ROL" >/dev/null 2>&1 ||
  aws_p iam create-role --role-name "$ROL" --assume-role-policy-document "$CONFIANZA" \
    --tags Key=Proyecto,Value="$NOMBRE" >/dev/null
aws_p iam attach-role-policy --role-name "$ROL" \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
# Permiso minimo: leer ESTE secreto, no todos los de la cuenta
aws_p iam put-role-policy --role-name "$ROL" --policy-name leer-el-secreto --policy-document \
  "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":\"secretsmanager:GetSecretValue\",\"Resource\":\"$SECRETO_ARN\"}]}"
ROL_ARN=$(aws_p iam get-role --role-name "$ROL" --query Role.Arn --output text)

echo "== 6. Red: la VPC por defecto y el grupo de seguridad del chatbot"
VPC=$(aws_p ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text)
SUBRED=$(aws_p ec2 describe-subnets --filters Name=vpc-id,Values="$VPC" Name=default-for-az,Values=true \
  --query 'Subnets[0].SubnetId' --output text)
SG=$(aws_p ec2 describe-security-groups --filters Name=group-name,Values="$NOMBRE" Name=vpc-id,Values="$VPC" \
  --query 'SecurityGroups[0].GroupId' --output text 2>/dev/null || true)
if [ -z "$SG" ] || [ "$SG" = "None" ]; then
  SG=$(aws_p ec2 create-security-group --group-name "$NOMBRE" --vpc-id "$VPC" \
    --description "Chatbot de la mesa de gastos (proyecto final)" --query GroupId --output text)
fi
# AWS_ACCESO decide quien puede entrar por el 8000:
#   publico (por defecto) -> 0.0.0.0/0, para que el tribunal pueda abrirlo desde cualquier sitio
#   mi-ip                 -> solo tu /32, util mientras se prueba
if [ "${ACCESO:-publico}" = "mi-ip" ]; then
  MI_IP=$(curl -s --max-time 10 https://checkip.amazonaws.com | tr -d '[:space:]')
  [ -n "$MI_IP" ] || { echo "STOP: no he podido averiguar tu IP publica" >&2; exit 1; }
  ORIGEN="$MI_IP/32"
else
  ORIGEN="0.0.0.0/0"
fi
# Se revocan las reglas anteriores: si la IP cambio, la de ayer deja de valer
aws_p ec2 describe-security-group-rules --filters Name=group-id,Values="$SG" \
  --query 'SecurityGroupRules[?!IsEgress].SecurityGroupRuleId' --output text | tr '\t' '\n' | while read -r id; do
  if [ -n "$id" ]; then  # "a && b" aqui abortaria el script por el set -e cuando la lista esta vacia
    aws_p ec2 revoke-security-group-ingress --group-id "$SG" --security-group-rule-ids "$id" >/dev/null
  fi
done
aws_p ec2 authorize-security-group-ingress --group-id "$SG" --protocol tcp --port 8000 \
  --cidr "$ORIGEN" >/dev/null
echo "   entra $ORIGEN por el puerto 8000"
if [ "$ORIGEN" = "0.0.0.0/0" ]; then
  echo "   ACCESO PUBLICO: cualquiera con la IP puede usar el chatbot y, con el, tu cuota de"
  echo "   Gemini y tu base de Neon. Es lo que se quiere para la demo, pero apagalo al terminar."
fi

echo "== 7. Cluster y definicion de tarea (los dos contenedores juntos)"
# El "service-linked role" de ECS: un rol que AWS se crea a si mismo la primera vez que una cuenta
# usa ECS. Si no existe, create-service falla con "Unable to assume the service linked role".
# Crearlo explicitamente evita depender de que lo genere otra llamada, y es idempotente.
aws_p iam create-service-linked-role --aws-service-name ecs.amazonaws.com >/dev/null 2>&1 || true
aws_p ecs describe-clusters --clusters "$CLUSTER" --query 'clusters[0].status' --output text 2>/dev/null | grep -q ACTIVE ||
  # Ojo: ECS es la UNICA de las cinco APIs que usa key=/value= en minuscula. ECR, IAM, EC2 y
  # Secrets Manager quieren Key=/Value=. No es una errata: es asi en AWS.
  aws_p ecs create-cluster --cluster-name "$CLUSTER" --tags key=Proyecto,value="$NOMBRE" >/dev/null

JSON=$(mktemp); trap 'rm -f "$JSON"' EXIT
cat > "$JSON" <<JSONEOF
{
  "family": "$TAREA",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "2048",
  "memory": "4096",
  "executionRoleArn": "$ROL_ARN",
  "containerDefinitions": [
    {
      "name": "mcp",
      "image": "$REGISTRO/$REPO_MCP:$VERSION",
      "essential": true,
      "environment": [
        {"name": "MCP_TRANSPORT", "value": "http"},
        {"name": "PORT", "value": "8001"}
      ],
      "logConfiguration": {"logDriver": "awslogs", "options": {
        "awslogs-group": "$LOGS", "awslogs-region": "$REGION", "awslogs-stream-prefix": "mcp"}}
    },
    {
      "name": "chatbot",
      "image": "$REGISTRO/$REPO_CHAT:$VERSION",
      "essential": true,
      "portMappings": [{"containerPort": 8000, "protocol": "tcp"}],
      "dependsOn": [{"containerName": "mcp", "condition": "START"}],
      "healthCheck": {
        "command": ["CMD-SHELL", "python -c \"import urllib.request as u;u.urlopen('http://localhost:8000/salud',timeout=5)\" || exit 1"],
        "interval": 30, "timeout": 10, "retries": 3, "startPeriod": 120
      },
      "environment": [
        {"name": "CLOUD", "value": "aws"},
        {"name": "MCP_URL", "value": "http://localhost:8001"},
        {"name": "LANGFUSE_HOST", "value": "${LF_HOST:-https://cloud.langfuse.com}"},
        {"name": "GEMINI_MODEL", "value": "${GEM_MODELO:-gemini-3.5-flash-lite}"}
      ],
      "secrets": [
        {"name": "DATABASE_URL", "valueFrom": "$SECRETO_ARN:DATABASE_URL::"},
        {"name": "LANGFUSE_PUBLIC_KEY", "valueFrom": "$SECRETO_ARN:LANGFUSE_PUBLIC_KEY::"},
        {"name": "LANGFUSE_SECRET_KEY", "valueFrom": "$SECRETO_ARN:LANGFUSE_SECRET_KEY::"},
        {"name": "GEMINI_API_KEY", "valueFrom": "$SECRETO_ARN:GEMINI_API_KEY::"}
      ],
      "logConfiguration": {"logDriver": "awslogs", "options": {
        "awslogs-group": "$LOGS", "awslogs-region": "$REGION", "awslogs-stream-prefix": "chatbot"}}
    }
  ]
}
JSONEOF
REVISION=$(aws_p ecs register-task-definition --cli-input-json "file://$JSON" \
  --query 'taskDefinition.taskDefinitionArn' --output text)
echo "   $REVISION"

echo "== 8. Servicio en Fargate (1 tarea, con IP publica)"
RED="awsvpcConfiguration={subnets=[$SUBRED],securityGroups=[$SG],assignPublicIp=ENABLED}"
ESTADO=$(aws_p ecs describe-services --cluster "$CLUSTER" --services "$SERVICIO" \
  --query 'services[0].status' --output text 2>/dev/null || echo NONE)
if [ "$ESTADO" = "ACTIVE" ]; then
  aws_p ecs update-service --cluster "$CLUSTER" --service "$SERVICIO" --task-definition "$REVISION" \
    --desired-count 1 --network-configuration "$RED" >/dev/null
else
  if [ "$ESTADO" = "INACTIVE" ]; then  # un servicio borrado hace semanas aun aparece: hay que quitarlo
    aws_p ecs delete-service --cluster "$CLUSTER" --service "$SERVICIO" --force >/dev/null
  fi
  # IAM es "eventualmente consistente": un rol recien creado puede tardar unos segundos en estar
  # disponible para otros servicios. Si create-service llega antes, falla. Se reintenta.
  for intento in 1 2 3 4 5; do
    if aws_p ecs create-service --cluster "$CLUSTER" --service-name "$SERVICIO" --task-definition "$REVISION" \
      --desired-count 1 --launch-type FARGATE --network-configuration "$RED" \
      --tags key=Proyecto,value="$NOMBRE" >/dev/null 2>&1; then
      break
    fi
    if [ "$intento" = "5" ]; then
      echo "   no se pudo crear el servicio; el error completo:" >&2
      aws_p ecs create-service --cluster "$CLUSTER" --service-name "$SERVICIO" --task-definition "$REVISION" \
        --desired-count 1 --launch-type FARGATE --network-configuration "$RED" \
        --tags key=Proyecto,value="$NOMBRE" >/dev/null
      exit 1
    fi
    echo "   intento $intento sin exito (IAM aun propagando); reintento en 15 s"
    sleep 15
  done
fi

echo "== 9. Esperando a que la tarea arranque (puede tardar 2-3 minutos: la imagen pesa)"
aws_p ecs wait services-stable --cluster "$CLUSTER" --services "$SERVICIO"
TAREA_ARN=$(aws_p ecs list-tasks --cluster "$CLUSTER" --service-name "$SERVICIO" --query 'taskArns[0]' --output text)
ENI=$(aws_p ecs describe-tasks --cluster "$CLUSTER" --tasks "$TAREA_ARN" \
  --query "tasks[0].attachments[0].details[?name=='networkInterfaceId'].value | [0]" --output text)
IP=$(aws_p ec2 describe-network-interfaces --network-interface-ids "$ENI" \
  --query 'NetworkInterfaces[0].Association.PublicIp' --output text)

echo
echo "== 10. Listo"
echo "Chatbot: http://$IP:8000"
echo "Salud:   curl http://$IP:8000/salud     (debe decir cloud=aws y un solo modelo: Gemini)"
echo
echo "OJO CON EL COSTE: Fargate cobra por segundo, no escala a cero. Son ~0,10 USD/hora."
echo "  bash aws/apagar.sh    deja la tarea a 0 (coste casi nulo, se vuelve a encender en 1 minuto)"
echo "  bash aws/limpiar.sh   borra TODO lo que ha creado este script"
echo "Acceso: $ORIGEN   ·  todo lleva la etiqueta Proyecto=$NOMBRE"
echo "Con ACCESO=mi-ip bash aws/desplegar.sh se limita la entrada a tu IP actual."
