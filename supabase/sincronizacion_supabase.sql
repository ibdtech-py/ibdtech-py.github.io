-- IBD-TECH: tabla de sincronizacion. Pegar en Supabase > SQL Editor > Run.
create table if not exists public.ops (
  seq bigint generated always as identity primary key,
  id  text not null unique,
  op  jsonb not null
);
alter table public.ops enable row level security;

drop policy if exists "leer"   on public.ops;
drop policy if exists "subir"  on public.ops;
create policy "leer"  on public.ops for select to authenticated using (true);
create policy "subir" on public.ops for insert to authenticated with check (true);
-- No hay politicas de update/delete: nadie puede modificar ni borrar lo ya subido.

-- Permisos para la cuenta de la tienda (necesarios si al crear el proyecto se desmarco el permiso automatico):
grant select, insert on public.ops to authenticated;
grant usage, select on all sequences in schema public to authenticated;
