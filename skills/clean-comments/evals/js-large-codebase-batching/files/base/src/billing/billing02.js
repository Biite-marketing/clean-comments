// billing02 helpers
// ---------------------------------------------

// add up the values
export function total_billing02(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_billing02(items) { return items.length; }

export function label_billing02(item) {
  return `billing02:` + item.id; // build the label
}
