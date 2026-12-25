// The shapes of the map, made in the browser from the border files: districts from their villages, provinces from
// their regencies.
import { feature, merge } from 'topojson-client';
import { codeLevel } from './regions.js';

// How many characters of a code name the regions one level below it.
export const CHILD_LENGTH = { 0: 2, 2: 5, 5: 8, 8: 13 };

const objectOf = (topology) => Object.values(topology.objects)[0];

// { code: geometry } for the regions with a code of this length, joined from the smaller ones.
function join(topology, length, prefix) {
  const groups = Map.groupBy(
    objectOf(topology).geometries.filter(({ type, properties }) => type && properties.code.startsWith(prefix)),
    ({ properties }) => properties.code.slice(0, length),
  );

  return [...groups].map(([code, geometries]) => ({
    type: 'Feature',
    properties: { code },
    geometry: geometries.length === 1 ? feature(topology, geometries[0]).geometry : merge(topology, geometries),
  }));
}

// The region that the map shows the inside of. A village and an island have nothing inside, so theirs is the one around
// them. Some islands only have a province: 35.00.40001 is in 35.
export function containerOf(code) {
  const level = codeLevel(code);

  if (level === 'village') {
    return code.slice(0, 8);
  }

  return level === 'island' ? code.slice(0, 5).replace(/\.00$/, '') : code;
}

// The regions one level below the container of `code`: provinces for an empty code, and the villages of its district
// for a village.
// `country` has the regencies, and `regency` the villages of the regency around the code.
export function childShapes(code, country, regency) {
  const container = containerOf(code);
  const prefix = container ? `${container}.` : '';

  return join(container.length < 5 ? country : regency, CHILD_LENGTH[container.length], prefix);
}

// The regions around the children, so that the reader can go to a neighbour. Next to the villages and districts, the
// regencies and provinces are too rough to draw a line around.
export function contextShapes(code, country, regency) {
  const container = containerOf(code);
  const isOutside = ({ properties }) => !container.startsWith(properties.code);
  const around = [];

  if (container.length >= 2) {
    around.push(...join(country, 2, '').filter(isOutside));
  }

  if (container.length >= 5) {
    around.push(...join(country, 5, container.slice(0, 2)).filter(isOutside));
  }

  if (container.length >= 8) {
    around.push(...join(regency, 8, '').filter(isOutside));
  }

  return around.map((shape) => ({
    ...shape,
    properties: { ...shape.properties, rough: container.length >= 5 && shape.properties.code.length < 8 },
  }));
}

// [west, south, east, north] of the shapes.
export function boundsOf(shapes) {
  const bounds = [180, 90, -180, -90];

  for (const { geometry } of shapes) {
    for (const polygon of geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates) {
      for (const [lng, lat] of polygon[0]) {
        bounds[0] = Math.min(bounds[0], lng);
        bounds[1] = Math.min(bounds[1], lat);
        bounds[2] = Math.max(bounds[2], lng);
        bounds[3] = Math.max(bounds[3], lat);
      }
    }
  }

  return bounds;
}
