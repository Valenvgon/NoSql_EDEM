# Infraestructura Terraform

Este directorio es la raíz de Terraform del laboratorio. Ejecuta aquí los
comandos de infraestructura; las aplicaciones permanecen en `../backend` y
`../frontend`.

Antes del primer despliegue, prepara las dependencias que viajarán junto con el
código. Cloud Run ejecuta este archivo sin una fase de `pip install`; por eso
se instalan ruedas compatibles con el Linux x86_64 de Cloud Run en `vendor/`.

```bash
cd ../backend
python -m pip install --upgrade --target vendor \
  --platform manylinux2014_x86_64 \
  --implementation cp \
  --python-version 3.12 \
  --only-binary=:all: \
  -r requirements.txt
cd ../infra
```

```bash
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan -out=tfplan
terraform apply tfplan
```

El archivo `main.tf` conecta cuatro módulos: APIs del proyecto, Firestore, API
Cloud Run y sitio estático. Las rutas hacia el backend y el frontend se
resuelven explícitamente desde `infra/`, por lo que no se debe ejecutar
Terraform desde la raíz del repositorio.

Para borrar los recursos de la práctica:

```bash
terraform destroy -var-file=terraform.tfvars
```
