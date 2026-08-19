/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        // Exact palette from the design spec — derived from the logo's blue,
        // with a separate fixed vocabulary for clinical safety states.
        brand: {
          darkest: "#123B5D",   // Deep Navy
          dark: "#075A9C",      // Primary Dark Blue
          DEFAULT: "#087FC1",   // Primary Blue
          light: "#EAF6FC",     // Light Blue
          lightest: "#F5FAFD",  // Very Light Blue
        },
        // Back-compat aliases so already-built pages keep working while
        // being migrated to the `brand` scale one by one.
        navy: {
          50: "#F5FAFD", 100: "#EAF6FC", 400: "#087FC1",
          700: "#075A9C", 800: "#123B5D", 900: "#123B5D",
        },
        ember: { 600: "#D64545", 800: "#8C2222" },
        // Fixed safety-status vocabulary — used everywhere a classification
        // appears. Four distinct states per the design spec (Emergency is
        // visually separate from generic Needs_Caution). Never repurpose.
        allowed: { 50: "#E7F6EE", 400: "#3FAE7A", 700: "#1F6B48" },
        caution: { 50: "#FDF1E2", 400: "#E08E2B", 700: "#8A5410" },
        emergency: { 50: "#FBE9E9", 400: "#D64545", 700: "#8C2222" },
        refused: { 50: "#F1F2F4", 400: "#9AA5B1", 700: "#4B535C" },
      },
      fontFamily: {
        display: ["Cairo", "Inter", "Tahoma", "sans-serif"],
        body: ["Inter", "Cairo", "sans-serif"],
        mono: ["'JetBrains Mono'", "monospace"],
      },
    },
  },
  plugins: [],
};
