import { readFileSync } from 'node:fs';
import path from 'node:path';
import { DATA_DIR, listTables } from '../../lib/data.js';

export const getStaticPaths = () => listTables().map((table) => ({ params: { table } }));

export const GET = ({ params }) =>
  new Response(readFileSync(path.join(DATA_DIR, `${params.table}.csv`)), {
    headers: { 'Content-Type': 'text/csv; charset=utf-8' },
  });
