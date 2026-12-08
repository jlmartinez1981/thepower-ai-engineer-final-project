#!/usr/bin/env bash
# Da permiso a GitHub Actions para desplegar en tu AWS SIN guardar ninguna clave (OIDC).
# Es el equivalente de azure/conectar_github.sh. Se ejecuta UNA vez, despues de aws/desplegar.sh.
#
# La idea es la misma que en Azure, con otros nombres: GitHub firma un token que dice "soy el
# workflow de la rama main de ESTE repositorio", AWS se fia de quien lo firma y, si el token
# cuadra, presta un rol. No hay ninguna AWS_SECRET_ACCESS_KEY por ningun lado.
#
# Uso:   REPO=jlmartinez1981/thepower-ai-engineer-final-project bash aws/conectar_github.sh
set -euo pipefail
cd "$(dirname "$0")/.."

leer() { grep -E "^$1=" .env | head -1 | cut -d= -f2-; }
PERFIL=$(leer AWS_PROFILE); REGION=$(leer AWS_REGION); CUENTA=$(leer AWS_ACCOUNT_ID); NOMBRE=$(leer AWS_NOMBRE)
: "${PERFIL:?Falta AWS_PROFILE en el .env}" "${REGION:?Falta AWS_REGION}" "${CUENTA:?Falta AWS_ACCOUNT_ID}"
: "${NOMBRE:?Falta AWS_NOMBRE}"
REPO=${REPO:?Pon tu repositorio: export REPO=jlmartinez1981/thepower-ai-engineer-final-project}
RAMA=${RAMA:-main}
ROL="$NOMBRE-github"
EMISOR="token.actions.githubusercontent.com"

export AWS_PAGER=''
aws_p() { command aws --profile "$PERFIL" --region "$REGION" "$@"; }

ACTUAL=$(aws_p sts get-caller-identity --query Account --output text)
[ "$ACTUAL" = "$CUENTA" ] || { echo "STOP: estas en la cuenta $ACTUAL y el .env dice $CUENTA" >&2; exit 1; }

PROVEEDOR_ARN="arn:aws:iam::$CUENTA:oidc-provider/$EMISOR"

echo "== 1. El proveedor OIDC de GitHub (uno por cuenta, se reutiliza si ya existe)"
# Es la pieza que dice "me fio de los tokens que firma GitHub". Desde 2023 AWS valida el
# certificado contra su propio almacen de confianza, asi que ya no hace falta la huella SHA-1.
if aws_p iam get-open-id-connect-provider --open-id-connect-provider-arn "$PROVEEDOR_ARN" >/dev/null 2>&1; then
  echo "   ya existia: $PROVEEDOR_ARN"
else
  aws_p iam create-open-id-connect-provider --url "https://$EMISOR" \
    --client-id-list sts.amazonaws.com >/dev/null
  echo "   creado: $PROVEEDOR_ARN"
fi

echo "== 2. Confianza: solo los tokens de GitHub para la rama $RAMA de $REPO"
# El "sub" es lo que de verdad cierra la puerta. Sin la condicion, CUALQUIER repositorio de
# GitHub podria pedir este rol: el proveedor por si solo no distingue de quien es el token.
#
# OJO: GitHub ya no firma ese "sub" solo con los nombres. Manda tambien los identificadores
# inmutables, con la forma propietario@id/repositorio@id, que son los que sobreviven a un
# renombrado del repositorio. Si el rol solo admite la forma con nombres, STS contesta
# "Not authorized to perform sts:AssumeRoleWithWebIdentity" y el CD se para en el primer
# paso sin mas explicacion. Se admiten las dos formas; siguen siendo literales exactos, no
# comodines, asi que la puerta sigue abierta solo para este repositorio y esta rama.
SUB_NOMBRES="repo:$REPO:ref:refs/heads/$RAMA"
IDS=$(curl -fsS "https://api.github.com/repos/$REPO" 2>/dev/null | python3 -c "
import json, sys
d = json.load(sys.stdin)
print('%s@%s/%s@%s' % (d['owner']['login'], d['owner']['id'], d['name'], d['id']))
" 2>/dev/null) || IDS=""
if [ -n "$IDS" ]; then
  SUBS="[\"$SUB_NOMBRES\", \"repo:$IDS:ref:refs/heads/$RAMA\"]"
else
  SUBS="\"$SUB_NOMBRES\""
  echo "   AVISO: la API publica de GitHub no ha contestado. Solo se admite la forma con"
  echo "          nombres, y es probable que el CD falle al pedir credenciales."
fi
CONFIANZA=$(cat <<JSON
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "$PROVEEDOR_ARN"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "$EMISOR:aud": "sts.amazonaws.com",
        "$EMISOR:sub": $SUBS
      }
    }
  }]
}
JSON
)
if aws_p iam get-role --role-name "$ROL" >/dev/null 2>&1; then
  aws_p iam update-assume-role-policy --role-name "$ROL" --policy-document "$CONFIANZA"
else
  aws_p iam create-role --role-name "$ROL" --assume-role-policy-document "$CONFIANZA" \
    --description "Despliegue desde GitHub Actions ($REPO)" \
    --max-session-duration 3600 --tags Key=Proyecto,Value="$NOMBRE" >/dev/null
fi
echo "   sub permitido: $SUB_NOMBRES"
if [ -n "$IDS" ]; then
  echo "   sub permitido: repo:$IDS:ref:refs/heads/$RAMA  (el que llega de verdad)"
fi

echo "== 3. Permisos: lo justo para subir dos imagenes y mover el servicio"
# Tres de las acciones de ECS no admiten permisos por recurso (AWS solo acepta "*" en ellas);
# las que si lo admiten van atadas a ESTE servicio y a ESTE rol. El workflow no puede crear
# recursos nuevos, ni leer el secreto, ni tocar nada de otro proyecto.
PERMISOS=$(cat <<JSON
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "EntrarEnElRegistro",
      "Effect": "Allow",
      "Action": "ecr:GetAuthorizationToken",
      "Resource": "*"
    },
    {
      "Sid": "SubirLasDosImagenes",
      "Effect": "Allow",
      "Action": [
        "ecr:BatchCheckLayerAvailability", "ecr:InitiateLayerUpload", "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload", "ecr:PutImage", "ecr:BatchGetImage",
        "ecr:GetDownloadUrlForLayer", "ecr:DescribeRepositories", "ecr:DescribeImages"
      ],
      "Resource": [
        "arn:aws:ecr:$REGION:$CUENTA:repository/$NOMBRE-chatbot",
        "arn:aws:ecr:$REGION:$CUENTA:repository/$NOMBRE-mcp"
      ]
    },
    {
      "Sid": "DefinicionDeTareaNoAdmiteRecurso",
      "Effect": "Allow",
      "Action": ["ecs:DescribeTaskDefinition", "ecs:RegisterTaskDefinition"],
      "Resource": "*"
    },
    {
      "Sid": "MoverSoloEsteServicio",
      "Effect": "Allow",
      "Action": ["ecs:UpdateService", "ecs:DescribeServices"],
      "Resource": "arn:aws:ecs:$REGION:$CUENTA:service/$NOMBRE/$NOMBRE-api"
    },
    {
      "Sid": "MirarLasTareasDeEsteCluster",
      "Effect": "Allow",
      "Action": ["ecs:ListTasks", "ecs:DescribeTasks"],
      "Resource": "*",
      "Condition": {"ArnEquals": {"ecs:cluster": "arn:aws:ecs:$REGION:$CUENTA:cluster/$NOMBRE"}}
    },
    {
      "Sid": "PasarSoloElRolDeEjecucion",
      "Effect": "Allow",
      "Action": "iam:PassRole",
      "Resource": "arn:aws:iam::$CUENTA:role/$NOMBRE-execution",
      "Condition": {"StringEquals": {"iam:PassedToService": "ecs-tasks.amazonaws.com"}}
    }
  ]
}
JSON
)
aws_p iam put-role-policy --role-name "$ROL" --policy-name desplegar --policy-document "$PERMISOS"
ROL_ARN=$(aws_p iam get-role --role-name "$ROL" --query Role.Arn --output text)

echo
echo "== 4. Copia esto en GitHub · Settings > Secrets and variables > Actions"
echo
echo "   Secret    AWS_ROLE_ARN = $ROL_ARN"
echo "   Variable  AWS_REGION   = $REGION"
echo "   Variable  AWS_NOMBRE   = $NOMBRE"
echo
echo "El ARN no es una contrasena: sin la confianza del paso 2 no sirve de nada. Va como Secret"
echo "igual, porque lleva dentro el numero de cuenta."
echo
echo "Comprueba que la rama se llama '$RAMA': el workflow y la condicion del paso 2 solo valen"
echo "para esa. Si tu rama es 'master', renombrala o relanza esto con RAMA=master."
