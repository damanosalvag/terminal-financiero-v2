export function isMarketOpen(): boolean {
  const now = new Date();
  const day = now.getDay();
  if (day === 0 || day === 6) return false;

  const et = new Date(
    now.toLocaleString("en-US", { timeZone: "America/New_York" })
  );
  const totalMinutes = et.getHours() * 60 + et.getMinutes();

  return totalMinutes >= 570 && totalMinutes < 960;
}
