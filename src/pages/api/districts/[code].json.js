import { groupTable } from '../../../lib/data.js';

export const getStaticPaths = () =>
  [...groupTable('districts', 'regency_code')].map(([code, rows]) => ({ params: { code }, props: { rows } }));

export const GET = ({ props }) => Response.json(props.rows);
