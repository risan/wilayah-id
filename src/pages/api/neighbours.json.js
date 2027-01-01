import { loadTable } from '../../lib/data.js';

export const GET = () => Response.json(loadTable('neighbours'));
