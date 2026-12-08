#!/usr/bin/env bash
# Deja el servicio a CERO tareas sin borrar nada. Es el "pausa" de AWS: Fargate deja de cobrar
# (lo unico que sigue costando es lo que ocupan las imagenes en ECR, centimos al mes) y volver a
# encenderlo es un comando, sin reconstruir ni volver a subir la imagen.
#
# Uso:  bash aws/apagar.sh          apaga
#       bash aws/apagar.sh 1        vuelve a encender una tarea
set -euo pipefail
cd "$(dirname "$0")/.."

leer() { grep -E "^$1=" .env | head -1 | cut -d= -f2-; }
PERFIL=$(leer AWS_PROFILE); REGION=$(leer AWS_REGION); CUENTA=$(leer AWS_ACCOUNT_ID); NOMBRE=$(leer AWS_NOMBRE)
: "${PERFIL:?Falta AWS_PROFILE en el .env}" "${CUENTA:?Falta AWS_ACCOUNT_ID}" "${NOMBRE:?Falta AWS_NOMBRE}"
CUANTAS=${1:-0}

export AWS_PAGER=''
aws_p() { command aws --profile "$PERFIL" --region "$REGION" "$@"; }

ACTUAL=$(aws_p sts get-caller-identity --query Account --output text)
[ "$ACTUAL" = "$CUENTA" ] || { echo "STOP: estas en la cuenta $ACTUAL y el .env dice $CUENTA" >&2; exit 1; }

aws_p ecs update-service --cluster "$NOMBRE" --service "$NOMBRE-api" --desired-count "$CUANTAS" -o json >/dev/null
echo "Servicio $NOMBRE-api -> $CUANTAS tarea(s)"
if [ "$CUANTAS" = "0" ]; then
  echo "Fargate deja de cobrar en cuanto la tarea muere (unos segundos)."
  echo "Para volver:  bash aws/apagar.sh 1"
else
  aws_p ecs wait services-stable --cluster "$NOMBRE" --services "$NOMBRE-api"
  T=$(aws_p ecs list-tasks --cluster "$NOMBRE" --service-name "$NOMBRE-api" --query 'taskArns[0]' --output text)
  E=$(aws_p ecs describe-tasks --cluster "$NOMBRE" --tasks "$T" \
    --query "tasks[0].attachments[0].details[?name=='networkInterfaceId'].value | [0]" --output text)
  IP=$(aws_p ec2 describe-network-interfaces --network-interface-ids "$E" \
    --query 'NetworkInterfaces[0].Association.PublicIp' --output text)
  # La IP publica es NUEVA en cada arranque: no es la misma de antes de apagar.
  echo "Chatbot: http://$IP:8000   (IP nueva; si tu IP de casa cambio, relanza aws/desplegar.sh)"
fi
