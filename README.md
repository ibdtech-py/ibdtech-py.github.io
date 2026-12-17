# IBD-TECH Gestión de Ventas

Programa de gestión de ventas, stock y ganancias.

## Cómo usarlo

| Dónde | Cómo |
|---|---|
| **Web** | Abre https://ibdtech-py.github.io |
| **Android** | Abre el enlace en Chrome → menú ⋮ → **Instalar aplicación** |
| **iPhone / iPad** | Abre el enlace en Safari → **Compartir** → **Añadir a pantalla de inicio** |
| **Windows** | Descarga `IBD-TECH-Setup.exe` desde [Releases](../../releases/latest) y ejecútalo |

Cuando hay una versión nueva, el programa muestra un aviso con el botón para actualizar.

## Usuarios y contraseñas (desde la versión 1.5)

En web, Android e iPhone se ingresa con usuario y contraseña (permisos: Administrador y Vendedor). El programa de Windows abre sin contraseña. El administrador crea y desactiva usuarios desde la pantalla **Usuarios**. Los pasos para activarlo en Supabase están en [`supabase/GUIA_USUARIOS.txt`](supabase/GUIA_USUARIOS.txt).

## Contenido del repositorio

- Raíz: la versión web / celular (se publica con GitHub Pages).
- `windows/`: el programa de Windows y sus archivos para crear el instalador.
- `supabase/`: scripts y función para la nube (sincronización, usuarios y permisos) y su guía.
- `.github/workflows/windows.yml`: arma el instalador de Windows automáticamente al crear una etiqueta `v*`.

Los datos del negocio no se guardan aquí: quedan en el equipo de cada usuario y, si se activa la sincronización, en el proyecto de Supabase del negocio.
