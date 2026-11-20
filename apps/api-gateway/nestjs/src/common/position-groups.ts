/** One filter chip covers the labels warehouses actually store (Defence vs Defender, Attack vs Forward). */
const GROUPS: string[][] = [
  ['goalkeeper', 'keeper', 'gk'],
  ['defender', 'defence', 'defense', 'centre-back', 'center-back', 'full-back', 'fullback', 'back'],
  ['midfielder', 'midfield'],
  ['forward', 'attacker', 'attack', 'offence', 'offense', 'striker', 'winger'],
];

export function positionNeedles(input: string): string[] {
  const key = input.trim().toLowerCase();
  if (!key) return [];
  const group = GROUPS.find((aliases) => aliases.includes(key));
  return group ?? [key];
}
