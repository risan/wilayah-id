// The districts and villages in the border file of a regency, as regions like those of regions.js.
import { groupOf } from './regions.js';

const pointOf = ({ lat, lng }) => (lat === null ? null : [lng, lat]);
const total = (values) => (values.includes(null) ? null : values.reduce((sum, value) => sum + value, 0));

export function regencyRegions(topology, regency) {
  const above = [regency.name, ...regency.parents];
  const properties = topology.objects.villages.geometries.map((geometry) => geometry.properties);
  const villagesOf = Map.groupBy(properties, ({ code }) => code.slice(0, 8));

  return topology.districts.flatMap((district) => {
    const villages = villagesOf.get(district.code);
    const shared = { group: groupOf(district.code) };

    return [
      {
        ...shared,
        code: district.code,
        level: 'district',
        name: district.name,
        parents: above,
        kind: null,
        villages: villages.length,
        postal: null,
        area: total(villages.map((village) => village.map_area_km2)),
        population: total(villages.map((village) => village.population)),
        point: pointOf(district),
      },
      ...villages.map((village) => ({
        ...shared,
        code: village.code,
        level: 'village',
        name: village.name,
        parents: [district.name, ...above],
        kind: village.type,
        villages: null,
        postal: village.postal_code,
        area: village.map_area_km2,
        population: village.population,
        point: pointOf(village),
      })),
    ];
  });
}
