// The villages of one regency with their shapes, or all regencies. The map uses the same files.
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { DATA_DIR, groupTable, loadTable } from '../../../lib/data.js';

export const getStaticPaths = () =>
  ['regencies', ...loadTable('regencies').map(({ code }) => code)].map((code) => ({ params: { code } }));

const readTopology = (code) => JSON.parse(readFileSync(path.join(DATA_DIR, 'borders', `${code}.json`), 'utf8'));

function withProperties(topology, name, rows, propertiesOf) {
  const shapes = new Map(Object.values(topology.objects)[0].geometries.map((shape) => [shape.properties.c, shape]));
  const geometries = rows.map((row) => {
    // A village without a shape is still in the file, with an empty geometry.
    const { properties, ...shape } = shapes.get(row.code) ?? { type: null };

    return { ...shape, properties: propertiesOf(row, properties?.a ?? null) };
  });

  return { ...topology, objects: { [name]: { type: 'GeometryCollection', geometries } } };
}

export function GET({ params: { code } }) {
  if (code === 'regencies') {
    return Response.json(
      withProperties(readTopology(code), 'regencies', loadTable('regencies'), (row) => ({
        code: row.code,
        name: row.name,
      })),
    );
  }

  const districts = groupTable('districts', 'regency_code').get(code);
  const villages = districts.flatMap((district) => groupTable('villages').get(district.code));

  return Response.json({
    ...withProperties(readTopology(code), 'villages', villages, (row, area) => ({
      code: row.code,
      name: row.name,
      type: row.type,
      postal_code: row.postal_code,
      population: row.population,
      // Measured on the map, because the decree has no area of a village.
      map_area_km2: area,
      lat: row.lat,
      lng: row.lng,
    })),
    districts: districts.map((row) => ({ code: row.code, name: row.name, lat: row.lat, lng: row.lng })),
  });
}
