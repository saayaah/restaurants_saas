interface Props {
  src?: string | null;
  name?: string;
  size?: number;
}

/** The restaurant's logo in a round holder. Until a logo is uploaded, a blank round placeholder shows in the same place. */
export default function BrandLogo({ src, name, size = 64 }: Props) {
  if (src) {
    return (
      <span
        style={{ width: size, height: size }}
        className="flex flex-none items-center justify-center overflow-hidden rounded-full bg-white p-2 shadow-md"
      >
        <img src={src} alt={name ? `${name} logo` : "Restaurant logo"} className="h-full w-full object-contain" />
      </span>
    );
  }
  return (
    <span
      aria-label="Restaurant logo placeholder"
      style={{ width: size, height: size }}
      className="flex flex-none items-center justify-center rounded-full border-2 border-dashed border-[#287653]/40 bg-[#E8F2EC] text-xs font-medium text-[#287653]"
    >
      Logo
    </span>
  );
}
