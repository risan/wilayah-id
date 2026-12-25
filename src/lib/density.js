// The colours of the map: one hue from few to many people. They are the same in every level, so they can be compared.
export const DENSITY_STEPS = [25, 100, 250, 1000, 5000, 15000];

const COLORS = {
  light: ['#fbe9dc', '#f7cfb0', '#f0ae7c', '#e48a4a', '#cc6420', '#ad4706', '#7f2d04'],
  dark: ['#2e231c', '#4a3020', '#6f4224', '#9c5a2a', '#cb7836', '#eba066', '#fbd3b0'],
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
