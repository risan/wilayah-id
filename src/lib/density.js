// The colours of the map: one hue from few to many people. They are the same in every level, so they can be compared.
export const DENSITY_STEPS = [25, 100, 250, 1000, 5000, 15000];

const COLORS = {
  light: ['#e2e5f3', '#c2c8e6', '#9ea7d6', '#7883c4', '#5462b0', '#36448f', '#1f2863'],
  dark: ['#262a40', '#323963', '#434f8a', '#5a69b3', '#7b89d2', '#a5b0ea', '#d5dbfb'],
};
const UNKNOWN = { light: '#d8d4ca', dark: '#3a3b3f' };

export const densityOf = ({ population, area }) => (population === null || !area ? null : population / area);

export function densityStep(density) {
  const step = DENSITY_STEPS.findIndex((limit) => density < limit);

  return step === -1 ? DENSITY_STEPS.length : step;
}

export const densityColor = (density, theme) =>
  density === null ? UNKNOWN[theme] : COLORS[theme][densityStep(density)];

export const densityColors = (theme) => COLORS[theme];
