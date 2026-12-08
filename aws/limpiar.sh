#!/usr/bin/env bash
# Borra TODO lo que creo aws/desplegar.sh y comprueba que no queda nada cobrable.
# AWS no tiene "grupo de recursos" como Azure, asi que hay que ir pieza por pieza y en orden:
# primero lo que depende de otra cosa (servicio -> cluster, reglas -> grupo de seguridad).
#
# Uso:  bash aws/limpiar.sh
set -euo pipefail
cd "$(dirname "$0")/.."

leer() { grep -E "^$1=" .env | head -1 | cut -d= -f2-; }
PERFIL=$(leer AWS_PROFILE); REGION=$(leer AWS_REGION); CUENTA=$(leer AWS_ACCOUNT_ID); NOMBRE=$(leer AWS_NOMBRE)
: "${PERFIL:?Falta AWS_PROFILE en el .env}" "${CUENTA:?Falta AWS_ACCOUNT_ID}" "${NOMBRE:?Falta AWS_NOMBRE}"

export AWS_PAGER=''
aws_p() { command aws --profile "$PERFIL" --region "$REGION" "$@"; }
intenta() { "$@" >/dev/null 2>&1 || true; }  # borrar lo que ya no esta no es un error

ACTUAL=$(aws_p sts get-caller-identity --query Account --output text)
[ "$ACTUAL" = "$CUENTA" ] || { echo "STOP: estas en la cuenta $ACTUAL y el .env dice $CUENTA" >&2; exit 1; }

echo "Esto va a BORRAR todo lo que empieza por '$NOMBRE' en la cuenta $CUENTA ($REGION)."
read -r -p "Escribe el nombre del proyecto para confirmar: " CONFIRMA
[ "$CONFIRMA" = "$NOMBRE" ] || { echo "Cancelado."; exit 1; }

echo "== 1. Servicio a cero y borrado"
intenta aws_p ecs update-service --cluster "$NOMBRE" --service "$NOMBRE-api" --desired-count 0
intenta aws_p ecs delete-service --cluster "$NOMBRE" --service "$NOMBRE-api" --force
echo "== 2. Definiciones de tarea (se marcan INACTIVE: AWS no las borra del todo, y son gratis)"
aws_p ecs list-task-definitions --family-prefix "$NOMBRE-tarea" --query 'taskDefinitionArns[]' --output text |
  tr '\t' '\n' | while read -r td; do
    if [ -n "$td" ]; then intenta aws_p ecs deregister-task-definition --task-definition "$td"; fi
  done
echo "== 3. Cluster"
intenta aws_p ecs delete-cluster --cluster "$NOMBRE"
echo "== 4. Imagenes y repositorios (--force: tambien las etiquetas de dentro)"
for r in "$NOMBRE-chatbot" "$NOMBRE-mcp"; do intenta aws_p ecr delete-repository --repository-name "$r" --force; done
echo "== 5. Secreto (sin periodo de gracia, para que no cuente)"
intenta aws_p secretsmanager delete-secret --secret-id "$NOMBRE/claves" --force-delete-without-recovery
echo "== 6. Rol de ejecucion"
intenta aws_p iam delete-role-policy --role-name "$NOMBRE-execution" --policy-name leer-el-secreto
intenta aws_p iam detach-role-policy --role-name "$NOMBRE-execution" \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
intenta aws_p iam delete-role --role-name "$NOMBRE-execution"
echo "== 7. Grupo de logs"
intenta aws_p logs delete-log-group --log-group-name "/gastos/$NOMBRE"
echo "== 8. Grupo de seguridad (hay que esperar a que la ENI de la tarea desaparezca)"
for _ in $(seq 1 12); do
  SG=$(aws_p ec2 describe-security-groups --filters Name=group-name,Values="$NOMBRE" \
    --query 'SecurityGroups[0].GroupId' --output text 2>/dev/null || echo None)
  if [ "$SG" = "None" ] || [ -z "$SG" ]; then break; fi
  if aws_p ec2 delete-security-group --group-id "$SG" >/dev/null 2>&1; then break; fi
  echo "   la interfaz de red sigue en uso; reintento en 15 s"; sleep 15
done

echo
echo "== Comprobacion final: no deberia quedar nada"
printf '  clusters ECS con ese nombre : %s\n' "$(aws_p ecs list-clusters --query "length(clusterArns[?contains(@,'$NOMBRE')])" --output text)"
printf '  repositorios ECR            : %s\n' "$(aws_p ecr describe-repositories --query "length(repositories[?contains(repositoryName,'$NOMBRE')])" --output text 2>/dev/null || echo 0)"
printf '  secretos                    : %s\n' "$(aws_p secretsmanager list-secrets --query "length(SecretList[?contains(Name,'$NOMBRE')])" --output text)"
printf '  roles IAM                   : %s\n' "$(aws_p iam list-roles --query "length(Roles[?contains(RoleName,'$NOMBRE')])" --output text)"
printf '  grupos de seguridad         : %s\n' "$(aws_p ec2 describe-security-groups --query "length(SecurityGroups[?GroupName=='$NOMBRE'])" --output text)"
echo
echo "La VPC por defecto NO se toca: es de la cuenta, no la creo este proyecto, y no cuesta nada."
echo "Neon, LangFuse y Google AI siguen en sus capas gratuitas."
