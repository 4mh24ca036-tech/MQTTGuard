/** The seven sections of the dashboard, in navigation order. */

export type NavigationId =
  | "overview"
  | "analyse"
  | "history"
  | "performance"
  | "categories"
  | "advanced"
  | "about";

export const navigation: { id: NavigationId; label: string; icon: string }[] = [
  { id: "overview", label: "Overview", icon: "◫" },
  { id: "analyse", label: "Start Analysis", icon: "⌁" },
  { id: "history", label: "Analysis History", icon: "▤" },
  { id: "performance", label: "Model Performance", icon: "▥" },
  { id: "categories", label: "Attack Categories", icon: "◇" },
  { id: "advanced", label: "Advanced Tools", icon: "⌗" },
  { id: "about", label: "About MQTTGuard", icon: "ⓘ" },
];
