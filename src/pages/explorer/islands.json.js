import { packIslands } from '../../lib/explorer-data.js';

export const GET = () => Response.json(packIslands());
