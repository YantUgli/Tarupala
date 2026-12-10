import {
  Activity,
  Bell,
  ChartColumn,
  ClipboardList,
  Cpu,
  Ellipsis,
  FileText,
  History,
  House,
  MapPinned,
  MessageSquare,
  Presentation,
  Settings,
  type LucideIcon,
} from "lucide-react";
import type { IconName } from "@/lib/nav";

export const NAV_ICONS: Record<IconName, LucideIcon> = {
  home: House,
  bell: Bell,
  chart: ChartColumn,
  report: FileText,
  message: MessageSquare,
  settings: Settings,
  census: ClipboardList,
  history: History,
  demo: Presentation,
  device: Cpu,
  blocks: MapPinned,
  health: Activity,
  more: Ellipsis,
};
