/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['-apple-system', 'BlinkMacSystemFont', '"SF Pro Text"', '"Helvetica Neue"', 'Arial', 'sans-serif'],
        mono: ['"IBM Plex Mono"', "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      colors: {
        // Minimal Google-like palette
        slate: {
          50: "#f8f9fa",
          100: "#f1f3f4",
          200: "#dadce0",
          300: "#d0d5da",
          400: "#80868b",
          500: "#5f6368",
          600: "#3c4043",
          700: "#202124",
          800: "#202124",
          900: "#202124",
          950: "#0b0d12",
        },
        blue: {
          600: "#1a73e8",
          700: "#2a7ae2",
        },
        green: {
          600: "#137333",
          700: "#1e8e45",
        },
        amber: {
          600: "#f9ab00",
          700: "#f4b400",
        },
        red: {
          600: "#d93025",
          700: "#f28b82",
        },
        cyan: {
          500: "#1a73e8",
        },
      },
      borderRadius: {
        sm: "4px",
        DEFAULT: "8px",
        md: "12px",
        lg: "16px",
        full: "9999px",
      },
      boxShadow: {
        sm: "0 1px 2px 0 rgb(60 64 67 / 8%), 0 0 0 1px rgb(60 64 67 / 5%)",
        md: "0 4px 8px 0 rgb(60 64 67 / 10%), 0 0 0 1px rgb(60 64 67 / 5%)",
        card: "0 1px 2px 0 rgb(60 64 67 / 6%), 0 0 0 1px rgb(60 64 67 / 4%)",
        none: "none",
      },
    },
  },
  plugins: [],
};
