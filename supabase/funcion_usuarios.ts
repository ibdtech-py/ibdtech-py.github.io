// IBD-TECH v1.5 - funcion "usuarios" (Supabase Edge Function).
// Sirve para que el ADMINISTRADOR cree usuarios, cambie contrasenas y permisos, y active o desactive personas
// desde dentro del programa. La llave secreta (service_role) la pone Supabase sola dentro de esta funcion:
// NUNCA se escribe aqui, ni en el programa, ni en GitHub.

const URL_ = Deno.env.get('SUPABASE_URL');
const SVC = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY');
const ANON = Deno.env.get('SUPABASE_ANON_KEY');
// Los usuarios internos se guardan como usuario@DOMINIO. Es un dominio que nadie puede usar para recibir correos.
const DOMINIO = Deno.env.get('IBD_DOMINIO') || 'ibdtech-py.github.io';

const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
};
const J = (obj, status = 200) =>
  new Response(JSON.stringify(obj), { status, headers: { ...CORS, 'Content-Type': 'application/json' } });
const fallo = (msg, status = 400) => J({ ok: false, error: msg }, status);

const hdr = (key, extra = {}) => ({ apikey: key, Authorization: 'Bearer ' + key, 'Content-Type': 'application/json', ...extra });
const rest = (path, opt = {}) => fetch(URL_ + '/rest/v1/' + path, { ...opt, headers: hdr(SVC, { Prefer: 'return=representation', ...(opt.headers || {}) }) });
const admin = (path, opt = {}) => fetch(URL_ + '/auth/v1/admin/' + path, { ...opt, headers: hdr(SVC) });

const RE_USUARIO = /^[a-z0-9]{3,20}$/;
const ROLES = ['admin', 'vendedor'];

async function quien(req) {
  const tok = (req.headers.get('authorization') || '').replace(/^Bearer\s+/i, '');
  if (!tok) return null;
  const r = await fetch(URL_ + '/auth/v1/user', { headers: { apikey: ANON, Authorization: 'Bearer ' + tok } });
  if (!r.ok) return null;
  const u = await r.json();
  if (!u || !u.id) return null;
  const p = await (await rest('perfiles?select=*&user_id=eq.' + encodeURIComponent(u.id))).json();
  return Array.isArray(p) && p[0] ? p[0] : null;
}
async function perfilDe(id) {
  const p = await (await rest('perfiles?select=*&user_id=eq.' + encodeURIComponent(String(id)))).json();
  return Array.isArray(p) && p[0] ? p[0] : null;
}
const claveOk = (c) => typeof c === 'string' && c.length >= 6 && c.length <= 72;

async function manejar(req) {
  if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
  if (req.method !== 'POST') return fallo('Método no permitido', 405);
  const yo = await quien(req);
  if (!yo || !yo.activo) return fallo('No tienes sesión activa en el programa.', 401);
  if (yo.rol !== 'admin') return fallo('Solo el administrador puede hacer esto.', 403);
  let b;
  try { b = await req.json(); } catch (e) { return fallo('Datos inválidos'); }

  if (b.accion === 'crear') {
    const usuario = String(b.usuario || '').trim().toLowerCase();
    const nombre = String(b.nombre || '').trim().slice(0, 40);
    if (!RE_USUARIO.test(usuario)) return fallo('El usuario debe tener entre 3 y 20 letras o números, sin espacios ni tildes.');
    if (!nombre) return fallo('Escribe el nombre completo.');
    if (!ROLES.includes(b.rol)) return fallo('Elige el permiso.');
    if (!claveOk(b.password)) return fallo('La contraseña debe tener al menos 6 caracteres.');
    const ya = await (await rest('perfiles?select=user_id&usuario=eq.' + encodeURIComponent(usuario))).json();
    if (Array.isArray(ya) && ya.length) return fallo('Ese usuario ya existe.');
    const cr = await admin('users', { method: 'POST', body: JSON.stringify({ email: usuario + '@' + DOMINIO, password: b.password, email_confirm: true }) });
    const au = await cr.json().catch(() => ({}));
    if (!cr.ok || !au.id) return fallo('No se pudo crear la cuenta: ' + (au.msg || au.message || au.error_description || cr.status));
    const ins = await rest('perfiles', { method: 'POST', body: JSON.stringify({ user_id: au.id, usuario, nombre, rol: b.rol, activo: true }) });
    if (!ins.ok) {
      await admin('users/' + au.id, { method: 'DELETE' });          // deshace la cuenta si no se pudo guardar el perfil
      return fallo('No se pudo guardar el usuario. Revisa que el script SQL se haya ejecutado.', 500);
    }
    return J({ ok: true, user_id: au.id, usuario });
  }

  const id = String(b.user_id || '');
  const p = id ? await perfilDe(id) : null;
  if (!p) return fallo('No encuentro a ese usuario.', 404);

  if (b.accion === 'password') {
    if (!claveOk(b.password)) return fallo('La contraseña debe tener al menos 6 caracteres.');
    const r = await admin('users/' + id, { method: 'PUT', body: JSON.stringify({ password: b.password }) });
    if (!r.ok) return fallo('No se pudo cambiar la contraseña.', 500);
    return J({ ok: true });
  }
  if (b.accion === 'rol') {
    if (id === yo.user_id) return fallo('No puedes cambiar tu propio permiso.');
    if (!ROLES.includes(b.rol)) return fallo('Elige el permiso.');
    const r = await rest('perfiles?user_id=eq.' + encodeURIComponent(id), { method: 'PATCH', body: JSON.stringify({ rol: b.rol }) });
    if (!r.ok) return fallo('No se pudo cambiar el permiso.', 500);
    return J({ ok: true });
  }
  if (b.accion === 'activo') {
    if (id === yo.user_id) return fallo('No puedes desactivarte a ti mismo.');
    const activo = !!b.activo;
    const r = await rest('perfiles?user_id=eq.' + encodeURIComponent(id), { method: 'PATCH', body: JSON.stringify({ activo }) });
    if (!r.ok) return fallo('No se pudo cambiar el estado.', 500);
    await admin('users/' + id, { method: 'PUT', body: JSON.stringify({ ban_duration: activo ? 'none' : '876000h' }) });
    return J({ ok: true });
  }
  return fallo('Acción desconocida.');
}

Deno.serve(async (req) => {
  try { return await manejar(req); } catch (e) { return fallo('Error inesperado: ' + (e && e.message ? e.message : e), 500); }
});
