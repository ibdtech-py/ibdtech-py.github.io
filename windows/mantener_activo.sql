-- IBD-TECH: consulta minima para mantener activo el proyecto (la usa la tarea automatica de GitHub).
-- Pegar en Supabase > SQL Editor > Run. No guarda ni muestra datos del negocio: solo devuelve la hora.
create or replace function public.ping() returns timestamptz
  language sql stable as $$ select now() $$;
grant execute on function public.ping() to anon, authenticated;
