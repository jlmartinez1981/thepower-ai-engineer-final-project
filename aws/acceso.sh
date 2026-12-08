#!/usr/bin/env bash
# Entrar en AWS y comprobar que estas en el proyecto correcto. Es el paso 0 de todo lo demas:
# desplegar.sh, apagar.sh y limpiar.sh dan por hecho que esto ya salio bien.
#
# Por que un script para dos comandos: el perfil de la CLI es un NOMBRE, no una cuenta. El mismo
# perfil puede apuntar hoy a un proyecto y manana a otro (la propia CLI avisa y pregunta si lo
# quieres cambiar). Asi que la identidad hay que COMPROBARLA contra el .env, no suponerla: lo que
# en Azure protegia el grupo de recursos, aqui hay que escribirlo.
#
# Uso:  bash aws/acceso.sh            entra solo si la sesion esta caducada, y comprueba
#       bash aws/acceso.sh --forzar   vuelve a entrar aunque la sesion siga viva
set -euo pipefail
cd "$(dirname "$0")/.."

leer() { grep -E "^$1=" .env | head -1 | cut -d= -f2-; }
PERFIL=$(leer AWS_PROFILE); REGION=$(leer AWS_REGION); CUENTA=$(leer AWS_ACCOUNT_ID); NOMBRE=$(leer AWS_NOMBRE)
: "${PERFIL:?Falta AWS_PROFILE en el .env}" "${REGION:?Falta AWS_REGION en el .env}"
: "${CUENTA:?Falta AWS_ACCOUNT_ID en el .env: sin el no se puede comprobar nada}"

export AWS_PAGER=''
FORZAR=${1:-}

echo "== 1. Lo que dice el .env"
printf '   perfil %s · region %s · cuenta %s · prefijo %s\n' "$PERFIL" "$REGION" "$CUENTA" "${NOMBRE:-(sin definir)}"

echo "== 2. Perfiles configurados en esta maquina"
aws configure list-profiles | sed 's/^/   /'
if ! aws configure list-profiles | grep -qx "$PERFIL"; then
  echo "STOP: el perfil '$PERFIL' no existe aqui. Creálo con 'aws login --profile $PERFIL'." >&2
  exit 1
fi
# A donde apunta el perfil AHORA, segun ~/.aws/config. No es una credencial: es el ARN del rol.
APUNTA=$(aws configure get login_session --profile "$PERFIL" 2>/dev/null || true)
[ -n "$APUNTA" ] && printf '   %s apunta a: %s\n' "$PERFIL" "$APUNTA"

echo "== 3. Sesion"
# aws login abre el navegador. En WSL no se abre solo: la CLI imprime la URL y se completa
# desde el navegador de Windows. Las credenciales que deja son TEMPORALES y caducan solas.
if [ "$FORZAR" = "--forzar" ]; then
  echo "   --forzar: entrando de nuevo"
  aws login --profile "$PERFIL" || aws sso login --profile "$PERFIL"
elif aws sts get-caller-identity --profile "$PERFIL" --region "$REGION" >/dev/null 2>&1; then
  echo "   la sesion sigue viva, no hace falta entrar"
else
  echo "   sesion caducada o inexistente: entrando"
  aws login --profile "$PERFIL" || aws sso login --profile "$PERFIL"
fi

echo "== 4. Identidad"
IDENTIDAD=$(aws sts get-caller-identity --profile "$PERFIL" --region "$REGION" --output json)
echo "$IDENTIDAD" | sed 's/^/   /'
ACTUAL=$(printf '%s' "$IDENTIDAD" | python3 -c 'import json,sys; print(json.load(sys.stdin)["Account"])')

echo "== 5. Veredicto"
if [ "$ACTUAL" != "$CUENTA" ]; then
  echo "   ESTAS EN LA CUENTA EQUIVOCADA: la sesion es de $ACTUAL y el .env dice $CUENTA." >&2
  echo "   O corriges AWS_ACCOUNT_ID en el .env, o entras con el perfil del otro proyecto." >&2
  echo "   No lances aws/desplegar.sh hasta que esto cuadre: pararia igual, pero mejor saberlo ya." >&2
  exit 1
fi
echo "   OK · cuenta $ACTUAL, la del .env · region $REGION"

echo "== 6. Permisos que necesita el despliegue (solo lectura, no se crea nada)"
comprobar() {
  printf '   %-24s ' "$1"
  shift
  if aws --profile "$PERFIL" --region "$REGION" "$@" >/dev/null 2>&1; then echo "OK"; else echo "SIN PERMISO"; fi
}
comprobar "ECR"             ecr describe-repositories
comprobar "ECS"             ecs list-clusters
comprobar "Secrets Manager" secretsmanager list-secrets --max-results 1
comprobar "CloudWatch Logs" logs describe-log-groups --limit 1
comprobar "EC2 (red)"       ec2 describe-vpcs --max-items 1
comprobar "IAM (roles)"     iam list-roles --max-items 1

echo "== 7. Que hay ya en la cuenta"
printf '   repositorios ECR : %s\n' "$(aws --profile "$PERFIL" --region "$REGION" ecr describe-repositories --query 'length(repositories)' --output text 2>/dev/null || echo '?')"
printf '   clusters ECS     : %s\n' "$(aws --profile "$PERFIL" --region "$REGION" ecs list-clusters --query 'length(clusterArns)' --output text 2>/dev/null || echo '?')"
printf '   secretos         : %s\n' "$(aws --profile "$PERFIL" --region "$REGION" secretsmanager list-secrets --query 'length(SecretList)' --output text 2>/dev/null || echo '?')"
printf '   VPC por defecto  : %s\n' "$(aws --profile "$PERFIL" --region "$REGION" ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text 2>/dev/null || echo '?')"

echo
echo "Listo. Siguiente paso: bash aws/desplegar.sh"
