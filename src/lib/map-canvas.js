// Draws the map. Loaded after the page, because the library is large.
import { AttributionControl, Map, NavigationControl, setWorkerUrl } from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import { densityColor } from './density.js';

setWorkerUrl(workerUrl);

const INDONESIA = [95, -11.1, 141.1, 6.1];
const BASE_STYLES = {
  light: 'https://tiles.openfreemap.org/styles/positron',
  dark: 'https://tiles.openfreemap.org/styles/dark',
};
const INK = {
  light: {
    land: '#f3f1ec',
    water: '#d5dfe4',
    line: '#fbfaf7',
    outline: '#a29c91',
    text: '#1b1a17',
    halo: '#fbfaf7',
    select: '#c4501b',
  },
  dark: {
    land: '#1f2023',
    water: '#101418',
    line: '#121315',
    outline: '#605c55',
    text: '#ebe8e1',
    halo: '#121315',
    select: '#f39550',
  },
};
// Our regions have their own names and borders, and buildings hide the colours.
const HIDDEN_LAYERS = ['place', 'boundary', 'building'];
// A base map that does not answer must not keep the map empty.
const BASE_STYLE_TIMEOUT = 4000;
const LABEL_FONT = ['Noto Sans Regular'];

const collection = (features) => ({ type: 'FeatureCollection', features });

function adapt(layer, theme, locale) {
  if (layer.id === 'background') {
    return { ...layer, paint: { ...layer.paint, 'background-color': INK[theme].land } };
  }

  if (layer['source-layer'] === 'water' && layer.type === 'fill') {
    return { ...layer, paint: { ...layer.paint, 'fill-color': INK[theme].water } };
  }

  if (layer['source-layer'] === 'water_name') {
    const name = ['coalesce', ['get', `name:${locale}`], ['get', 'name:latin'], ['get', 'name']];

    return { ...layer, layout: { ...layer.layout, 'text-field': name } };
  }

  return layer;
}

// Without the base map, the shapes still work.
async function loadStyle(theme, locale) {
  // Not AbortSignal.timeout, which iOS 15 does not have.
  const request = new AbortController();
  const timer = setTimeout(() => request.abort(), BASE_STYLE_TIMEOUT);

  try {
    const response = await fetch(BASE_STYLES[theme], { signal: request.signal });

    if (!response.ok) {
      throw new Error(`Base map: ${response.status}`);
    }

    const style = await response.json();

    return {
      ...style,
      layers: style.layers
        .filter((layer) => !HIDDEN_LAYERS.includes(layer['source-layer']))
        .map((layer) => adapt(layer, theme, locale)),
    };
  } catch (error) {
    console.warn(error);

    return {
      version: 8,
      sources: {},
      layers: [{ id: 'background', type: 'background', paint: { 'background-color': INK[theme].land } }],
    };
  } finally {
    clearTimeout(timer);
  }
}

export async function createMap(container, { theme, labels, onHover, onPick }) {
  const map = new Map({
    container,
    style: await loadStyle(theme, labels.locale),
    bounds: INDONESIA,
    fitBoundsOptions: { padding: 16 },
    maxBounds: [60, -55, 176, 50],
    maxZoom: 17,
    dragRotate: false,
    pitchWithRotate: false,
    attributionControl: false,
    locale: {
      'NavigationControl.ZoomIn': labels.zoomIn,
      'NavigationControl.ZoomOut': labels.zoomOut,
      'Map.Title': labels.mapLabel,
    },
  });
  let scene = { children: [], context: [], names: [], marker: null, selected: '', opacity: 1 };
  let hovered = '';

  map.touchZoomRotate.disableRotation();
  map.addControl(new NavigationControl({ showCompass: false }), 'top-right');
  map.addControl(new AttributionControl({ compact: true }), 'bottom-right');

  function draw() {
    const ink = INK[theme];
    const shapes = collection([
      ...scene.context.map((shape) => ({
        ...shape,
        properties: { ...shape.properties, own: false },
      })),
      ...scene.children.map((shape) => ({
        ...shape,
        properties: { ...shape.properties, color: densityColor(shape.properties.density, theme), own: true },
      })),
    ]);
    const names = collection(
      scene.names.map(({ point, ...properties }) => ({
        type: 'Feature',
        properties,
        geometry: { type: 'Point', coordinates: point },
      })),
    );
    const marker = collection(
      scene.marker ? [{ type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: scene.marker } }] : [],
    );

    if (map.getSource('regions')) {
      map.getSource('regions').setData(shapes);
      map.getSource('names').setData(names);
      map.getSource('marker').setData(marker);
    } else {
      addLayers(shapes, names, marker, ink);
    }

    map.setPaintProperty('fill', 'fill-opacity', ['case', ['get', 'own'], scene.opacity, 0]);
    map.setFilter('selected', ['==', ['get', 'code'], scene.selected]);
  }

  function addLayers(shapes, names, marker, ink) {
    // The shapes go under the names of roads and rivers.
    const above = map.getStyle().layers.find(({ type }) => type === 'symbol')?.id;

    map.addSource('regions', {
      type: 'geojson',
      data: shapes,
      tolerance: 0.2,
      attribution: labels.attribution,
    });
    map.addSource('names', { type: 'geojson', data: names });
    map.addSource('marker', { type: 'geojson', data: marker });
    map.addLayer(
      {
        id: 'fill',
        type: 'fill',
        source: 'regions',
        paint: { 'fill-color': ['coalesce', ['get', 'color'], ink.land] },
      },
      above,
    );
    map.addLayer(
      {
        id: 'line',
        type: 'line',
        source: 'regions',
        paint: {
          'line-color': ['case', ['get', 'own'], ink.line, ink.outline],
          'line-width': ['interpolate', ['linear'], ['zoom'], 4, 0.5, 10, 1.2],
          // The rough borders around a regency do not fit its own exact ones.
          'line-opacity': ['case', ['==', ['get', 'rough'], true], 0, 1],
        },
      },
      above,
    );

    for (const [id, width] of [
      ['hovered', 2],
      ['selected', 3],
    ]) {
      map.addLayer({
        id,
        type: 'line',
        source: 'regions',
        filter: ['==', ['get', 'code'], ''],
        layout: { 'line-join': 'round' },
        paint: { 'line-color': ink.select, 'line-width': width },
      });
    }

    map.addLayer({
      id: 'marker',
      type: 'circle',
      source: 'marker',
      paint: {
        'circle-radius': 7,
        'circle-color': ink.select,
        'circle-stroke-color': ink.halo,
        'circle-stroke-width': 2,
      },
    });

    // The letters come with the base map.
    if (map.getStyle().glyphs) {
      map.addLayer({
        id: 'names',
        type: 'symbol',
        source: 'names',
        layout: {
          'text-field': ['get', 'name'],
          'text-font': LABEL_FONT,
          'text-size': 12,
          'text-max-width': 7,
          'symbol-sort-key': ['get', 'order'],
        },
        paint: { 'text-color': ink.text, 'text-halo-color': ink.halo, 'text-halo-width': 1.5 },
      });
    }
  }

  function hover(code) {
    if (code !== hovered) {
      hovered = code;
      map.getCanvas().style.cursor = code ? 'pointer' : '';

      if (map.getLayer('hovered')) {
        map.setFilter('hovered', ['==', ['get', 'code'], code]);
      }
    }
  }

  map.on('style.load', draw);
  map.on('mousemove', 'fill', ({ features, point }) => {
    hover(features[0].properties.code);
    onHover(hovered, point);
  });
  map.on('mouseleave', 'fill', () => {
    hover('');
    onHover('', null);
  });
  map.on('click', 'fill', ({ features }) => onPick(features[0].properties.code));

  return {
    hover,
    show(next, bounds) {
      scene = next;

      // Before the style is there, `style.load` draws the newest scene.
      if (map.isStyleLoaded() || map.getSource('regions')) {
        draw();
      }

      if (bounds) {
        map.fitBounds(bounds, {
          padding: 32,
          maxZoom: 14,
          duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 700,
        });
      }
    },
    async setTheme(next) {
      theme = next;

      const style = await loadStyle(next, labels.locale);

      // The reader can change the theme again before the style is there.
      if (theme === next) {
        map.setStyle(style, { diff: false });
      }
    },
    remove: () => map.remove(),
  };
}
