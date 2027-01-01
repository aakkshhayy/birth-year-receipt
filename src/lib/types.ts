export type Text = { en: string; [lang: string]: any }; // {en: '...', es: '...'}
export interface Era { to: number; code: string; name: string; symbol: string; per: number; decimals: number }
export interface Item { id: string; name: Text; src: string; tier: 'official' | 'press'; group: 'retail' | 'farm' | 'ref'; note?: Text; show?: boolean; old?: boolean; y: Record<string, number>; now: [number, string]; peg?: number[] }
export interface Country {
  code: string; name: Text; region: string; launch: boolean; locale: string;
  currency: { code: string; name: string; decimals: number; whole: boolean; symbol?: string };
  eras: Era[]; years: [number, number]; gaps: number[]; note?: Text & { until: number };
  cpi: { y: Record<string, [number, number]>; now: string } | null; items: Item[];
}
export interface IndexEntry { code: string; name: Text; region: string; launch: boolean; locale: string; years: [number, number]; gaps: number[]; cur: string }
export interface Line { id: string; name: string; note?: string; show: boolean; old: boolean; src: string; tier: string; retail: boolean; farm: boolean; then: number; now: number; nowDate: string; times: number; peg: boolean }
export interface Receipt {
  country: Country; year: number; era: Era | null; lines: Line[]; dropped: number;
  basket: { then: number; now: number; times: number; count: number } | null;
  cpi: { then: number; now: number; date: string } | null; jump: Line; serial: string;
}
