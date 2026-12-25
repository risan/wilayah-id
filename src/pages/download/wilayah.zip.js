import { buildZip } from '../../lib/downloads.js';

export const GET = () => new Response(buildZip(), { headers: { 'Content-Type': 'application/zip' } });
