import { groupTable } from '../../../lib/data.js';

export const getStaticPaths = () =>
  [...groupTable('villages')].map(([code, rows]) => ({ params: { code }, props: { rows } }));

export const GET = ({ props }) => Response.json(props.rows);
