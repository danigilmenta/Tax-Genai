/**
 * Formats a number as Indian Currency (e.g. 1000000 -> ₹10,00,000)
 */
export const formatIndianCurrency = (amount) => {
  if (amount === undefined || amount === null || isNaN(amount)) return "₹0";
  return "₹" + Number(amount).toLocaleString("en-IN", {
    maximumFractionDigits: 2
  });
};

/**
 * Converts a number to Indian system word equivalent (e.g. 150000 -> 1.5 Lakh)
 */
export const formatIndianWords = (amount) => {
  if (amount === undefined || amount === null || isNaN(amount) || Number(amount) === 0) {
    return "";
  }
  const num = Number(amount);
  if (num >= 10000000) {
    const cr = num / 10000000;
    return `${cr.toFixed(2).replace(/\.00$/, "")} Crore`;
  }
  if (num >= 100000) {
    const lakh = num / 100000;
    return `${lakh.toFixed(2).replace(/\.00$/, "")} Lakh`;
  }
  if (num >= 1000) {
    const thousand = num / 1000;
    return `${thousand.toFixed(2).replace(/\.00$/, "")} Thousand`;
  }
  return num.toString();
};
