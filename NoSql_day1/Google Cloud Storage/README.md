# Cloud Storage: publicar un currículum web

En esta práctica se crea un bucket público de **Google Cloud Storage** y se publica en él una web estática. No hay una API ni scripts Python: los archivos HTML y CSS se suben directamente al bucket con Google Cloud CLI.

```text
resource/index.html + styles.css + 404.html
                    │
                    └──> bucket público de Cloud Storage ──> URL web
```

## Qué hay en cada carpeta

| Ruta | Contenido |
| --- | --- |
| `resource/index.html` | Página principal del currículum. Edita aquí tus textos y enlaces. |
| `resource/styles.css` | Estilos de la página. |
| `resource/404.html` | Página que se configura como respuesta para una ruta no encontrada. |
| `infra/main.tf` | Crea el bucket, configura la web estática y concede lectura pública. |
| `infra/variables.tf` | Declara el proyecto, nombre y ubicación del bucket. |
| `infra/outputs.tf` | Muestra el nombre del bucket y la URL de `index.html`. |
| `infra/terraform.tfvars.example` | Plantilla para tu configuración local. |

## Antes de empezar

Necesitas un proyecto de Google Cloud de prácticas con facturación activa, Google Cloud CLI (`gcloud`) y Terraform 1.5 o superior. Tu cuenta debe poder habilitar servicios, crear buckets y modificar sus permisos IAM.

> **Importante:** este laboratorio hace públicos los archivos del bucket. No subas contraseñas, claves, datos personales o cualquier archivo que no quieras que pueda leer cualquier persona.

Desde `NoSql_day1/Google Cloud Storage`, autentícate y habilita Cloud Storage. Sustituye `ID_DE_TU_PROYECTO` por el ID real del proyecto:

```bash
gcloud auth application-default login
gcloud config set project ID_DE_TU_PROYECTO
gcloud services enable storage.googleapis.com --project=ID_DE_TU_PROYECTO
```

El primer comando proporciona las credenciales que usa Terraform. El segundo hace que los comandos `gcloud storage` trabajen por defecto con el proyecto correcto. El tercero es necesario porque este Terraform no habilita la API por sí mismo.

## Ruta rápida

1. Copia la plantilla y edita proyecto y bucket.

   ```bash
   cp infra/terraform.tfvars.example infra/terraform.tfvars
   ```

2. Deja `infra/terraform.tfvars` con valores como estos:

   ```hcl
   project_id  = "ID_DE_TU_PROYECTO"
   bucket_name = "edem-nombre-apellido-2026"
   location    = "EU"
   ```

   El nombre del bucket debe ser único en todo Google Cloud, estar en minúsculas y no contener espacios. Si `terraform apply` informa de que ya existe, elige otro nombre.

3. Crea el bucket:

   ```bash
   terraform -chdir=infra init
   terraform -chdir=infra plan
   terraform -chdir=infra apply
   ```

4. Edita `resource/index.html` y, si quieres, `resource/styles.css`. Después sube los tres archivos:

   ```bash
   gcloud storage cp resource/index.html resource/styles.css resource/404.html gs://NOMBRE_DEL_BUCKET/
   ```

5. Muestra la URL y ábrela en el navegador:

   ```bash
   terraform -chdir=infra output -raw website_url
   ```

   La URL que se muestra termina en `index.html`. También puedes comprobar que los objetos existen:

   ```bash
   gcloud storage ls gs://NOMBRE_DEL_BUCKET/
   ```

## Qué crea Terraform

Al ejecutar `terraform apply`, se crean y configuran estos recursos:

| Recurso | Configuración del laboratorio |
| --- | --- |
| Bucket de Cloud Storage | Nombre y ubicación indicados en `terraform.tfvars`; acceso uniforme a nivel de bucket. |
| Configuración web | Página principal `index.html` y página de error `404.html`. |
| Permiso IAM | `allUsers` recibe `roles/storage.objectViewer`, es decir, lectura pública de los objetos. |
| Borrado | `force_destroy = true`: Terraform puede borrar el bucket aunque contenga archivos. |

Puedes consultar los datos que Terraform ha guardado como salida en cualquier momento:

```bash
terraform -chdir=infra output
```

`bucket_name` es el nombre que debes usar en los comandos `gcloud storage`. `website_url` es la dirección pública de `index.html` una vez que lo hayas subido.

## Publicar y actualizar la web

Antes de la primera subida, personaliza el contenido de `resource/index.html`. Si añades imágenes, guárdalas dentro de `resource/`, referencia en el HTML la ruta que corresponda y súbelas también. Por ejemplo:

```bash
gcloud storage cp resource/foto.jpg gs://NOMBRE_DEL_BUCKET/foto.jpg
```

Cada vez que cambies HTML, CSS o una imagen, vuelve a ejecutar el comando de copia. Volver a subir un archivo con el mismo nombre reemplaza su versión publicada:

```bash
gcloud storage cp resource/index.html resource/styles.css resource/404.html gs://NOMBRE_DEL_BUCKET/
```

Para una comprobación rápida desde la terminal:

```bash
curl -I "$(terraform -chdir=infra output -raw website_url)"
```

Debe aparecer una respuesta `200`. Si el navegador conserva una versión antigua, prueba una recarga forzada.

## Problemas habituales

| Mensaje o síntoma | Qué comprobar |
| --- | --- |
| `Bucket ... already exists` | El nombre debe ser único mundialmente. Cambia `bucket_name` y vuelve a aplicar Terraform. |
| Error de permisos al aplicar | Comprueba que has ejecutado `gcloud auth application-default login` con una cuenta que pueda crear buckets y modificar IAM. |
| Error al conceder acceso público | Una política de la organización puede bloquear `allUsers`. Pide al responsable del proyecto un entorno de prácticas que permita buckets públicos; no elimines esa política por tu cuenta. |
| `404` al abrir la URL | Comprueba que has subido exactamente `index.html` a la raíz del bucket y que usas la URL mostrada por `terraform output`. |
| La página no carga los estilos o imágenes | Comprueba que los nombres y rutas del HTML coinciden exactamente con los objetos subidos al bucket. |

## Eliminar los recursos

Cuando termines, desde esta carpeta ejecuta:

```bash
terraform -chdir=infra plan -destroy
terraform -chdir=infra destroy
```

**Este comando borra permanentemente el bucket y todos los archivos que contiene**, incluidos los que hayas subido manualmente, porque `force_destroy` está activado. Guarda una copia local de cualquier archivo que quieras conservar. Terraform no borra el proyecto de Google Cloud ni deshabilita la API de Cloud Storage.
