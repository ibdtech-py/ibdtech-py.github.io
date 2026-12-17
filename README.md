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

## Contenido del repositorio

- Raíz: la versión web / celular (se publica con GitHub Pages).
- `windows/`: el programa de Windows y sus archivos para crear el instalador.
- `.github/workflows/windows.yml`: arma el instalador de Windows automáticamente al crear una etiqueta `v*`.

Los datos del negocio no se guardan aquí: quedan en el equipo de cada usuario y, si se activa la sincronización, en el proyecto de Supabase del negocio.
