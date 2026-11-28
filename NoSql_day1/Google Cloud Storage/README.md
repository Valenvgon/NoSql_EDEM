# Currículum en Google Cloud Storage

Esta configuración crea un bucket público de Cloud Storage para alojar una web
estática. `infra/` contiene Terraform y `resource/` los archivos de la web.
Terraform configura el bucket y el permiso de lectura pública; tú editas,
subes y actualizas los archivos HTML y CSS manualmente.

## Preparación

Necesitas Terraform, Google Cloud CLI y un proyecto de Google Cloud con
facturación y la API de Cloud Storage habilitadas. Tu cuenta debe poder crear
buckets y modificar sus permisos. La configuración de tu organización también
debe permitir el acceso público al bucket.

Autentícate para que Terraform pueda usar tus credenciales:

```bash
gcloud auth application-default login
```

## Crear el bucket

Desde esta carpeta, entra en `infra/`, copia el archivo de ejemplo y edita los valores:

```bash
cd infra
cp terraform.tfvars.example terraform.tfvars
```

En `terraform.tfvars`, indica el ID de tu proyecto y un nombre de bucket en
minúsculas que sea único en todo Google Cloud. Después ejecuta:

```bash
terraform init
terraform plan
terraform apply
```

Revisa el plan antes de confirmar. Al finalizar verás el nombre del bucket y
la URL pública de `index.html`. El bucket puede generar costes de almacenamiento
y transferencia según el uso.

## Subir la web

Revisa y actualiza tus datos en `resource/index.html`. Puedes personalizar el
diseño en `resource/styles.css`. Después, en la
consola de Google Cloud, abre **Cloud Storage > Buckets**, selecciona tu bucket
y usa **Subir archivos** para subir `index.html`, `styles.css` y `404.html` a
la raíz del bucket. Sube también cualquier imagen que añadas, respetando las
rutas que uses en el HTML.

También puedes subir los archivos desde `infra/` con:

```bash
gcloud storage cp ../resource/index.html ../resource/styles.css ../resource/404.html gs://NOMBRE_DEL_BUCKET/
```

Abre la URL `website_url` que muestra Terraform tras subir `index.html`.
Los objetos subidos al bucket serán públicos, así que no incluyas información
que no quieras compartir. El acceso de escritura sigue requiriendo permisos.

## Eliminar el bucket

El bucket tiene `force_destroy = true`: al ejecutar `terraform destroy`,
Terraform borrará también todos los archivos que hayas subido al bucket.
Guarda una copia de los archivos que quieras conservar antes de continuar.

Si acabas de activar `force_destroy` en un bucket existente, primero ejecuta
`terraform apply` y revisa el plan para registrar el cambio en el estado de
Terraform. Después ejecuta `terraform destroy` desde `infra/` y confirma el
plan de eliminación.
