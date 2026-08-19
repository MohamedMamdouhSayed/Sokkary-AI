export default function Logo({ size = 40, withText = true }) {
  return (
    <div className="flex items-center gap-2">
      <img
        src="/logo.jpg"
        alt="Sokkary"
        style={{ width: size, height: size, borderRadius: "9999px", objectFit: "cover" }}
      />
      {withText && (
        <span className="font-display font-bold text-navy-700 text-lg tracking-wide">
          Sokkary
        </span>
      )}
    </div>
  );
}
