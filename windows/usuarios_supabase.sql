-- IBD-TECH v1.5: usuarios, permisos y contrasenas.
-- Pegar COMPLETO en Supabase > SQL Editor > Run.  (Antes: ya debes haber ejecutado sincronizacion_supabase.sql)
-- ANTES DE EJECUTAR: cambia PON_AQUI_TU_CORREO (mas abajo, parte 4) por el correo con el que entras a la sincronizacion.

-- 1) Lista de usuarios del programa
create table if not exists public.perfiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  usuario text not null unique,
  nombre  text not null default '',
  rol     text not null check (rol in ('admin','vendedor')),
  activo  boolean not null default true,
  creado  timestamptz not null default now()
);
alter table public.perfiles enable row level security;

-- 2) Funciones auxiliares (preguntan quien es el usuario que esta conectado)
create or replace function public.ibd_activo() returns boolean
  language sql stable security definer set search_path = public as
$$ select exists (select 1 from public.perfiles where user_id = auth.uid() and activo) $$;
create or replace function public.ibd_admin() returns boolean
  language sql stable security definer set search_path = public as
$$ select exists (select 1 from public.perfiles where user_id = auth.uid() and activo and rol = 'admin') $$;
create or replace function public.ibd_usuario() returns text
  language sql stable security definer set search_path = public as
$$ select usuario from public.perfiles where user_id = auth.uid() and activo $$;
revoke all on function public.ibd_activo(), public.ibd_admin(), public.ibd_usuario() from public;
grant execute on function public.ibd_activo(), public.ibd_admin(), public.ibd_usuario() to authenticated;

-- 3) Reglas de seguridad
-- Cada persona ve su propio perfil; el administrador ve todos. Nadie modifica perfiles desde la app:
-- eso lo hace solo la funcion "usuarios" (con la llave secreta, que queda dentro de Supabase).
drop policy if exists "ver perfiles" on public.perfiles;
create policy "ver perfiles" on public.perfiles for select to authenticated
  using (user_id = auth.uid() or public.ibd_admin());
grant select on public.perfiles to authenticated;

-- Registros (ventas, compras, etc.): solo leen los usuarios activos.
-- Subir: el administrador todo; el vendedor solo lo suyo y sin editar/borrar/reiniciar.
drop policy if exists "leer"  on public.ops;
drop policy if exists "subir" on public.ops;
create policy "leer" on public.ops for select to authenticated using (public.ibd_activo());
create policy "subir" on public.ops for insert to authenticated with check (
  public.ibd_admin()
  or ( public.ibd_activo()
       and (op ->> 'u') = public.ibd_usuario()
       and (op ->> 'type') not in ('init','lot.del','lot.edit','product.del','sale.del','client.del','service.del',
                                   'expense.del','reset','trash.restore','trash.purge','trash.empty') )
);

-- 4) Tu cuenta pasa a ser ADMINISTRADOR (cambia el correo por el tuyo, dejando las comillas)
insert into public.perfiles (user_id, usuario, nombre, rol)
select id, 'ivan', 'Ivan Baez', 'admin' from auth.users where email = 'PON_AQUI_TU_CORREO'
on conflict do nothing;

-- Revision: debe mostrar UNA fila con tu usuario y rol admin. Si sale vacio, el correo esta mal escrito.
select usuario, nombre, rol, activo from public.perfiles;
