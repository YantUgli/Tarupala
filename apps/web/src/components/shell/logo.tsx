import { Sprout } from "lucide-react";

/**
 * Placeholder mark until the official SVG logo exists (DESIGN.md: no raster logo as final
 * asset, butir 13): white tile with a primary sprout, as in the D06 header.
 */
export function LogoMark() {
  return (
    <span aria-hidden className="grid size-10 shrink-0 place-items-center rounded-md bg-card text-primary stage:size-12">
      <Sprout className="size-6 stage:size-7" />
    </span>
  );
}
