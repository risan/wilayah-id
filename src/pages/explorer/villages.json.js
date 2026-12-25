import { packVillages } from '../../lib/explorer-data.js';

export const GET = () => Response.json(packVillages());
