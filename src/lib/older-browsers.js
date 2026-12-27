// The map uses Map.groupBy, which iPhones have since iOS 17.4.
if (!Map.groupBy) {
  Map.groupBy = (items, keyOf) => {
    const groups = new Map();
    let index = 0;

    for (const item of items) {
      const key = keyOf(item, index);

      index += 1;

      if (groups.has(key)) {
        groups.get(key).push(item);
      } else {
        groups.set(key, [item]);
      }
    }

    return groups;
  };
}
