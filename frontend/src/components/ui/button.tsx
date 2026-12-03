import type { ButtonHTMLAttributes } from "react";
import { cn } from "../../lib/utils";

type Variant = "primary" | "outline" | "ghost";

export function Button({
  variant = "outline",
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  const styles: Record<Variant, string> = {
    primary: "bg-stone-900 text-white hover:bg-stone-700 border-transparent",
    outline: "bg-white text-stone-800 border-stone-300 hover:bg-stone-50",
    ghost: "bg-transparent text-stone-700 border-transparent hover:bg-stone-100",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-md border px-3 py-2 text-sm font-medium transition disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-stone-900",
        styles[variant],
        className,
      )}
      {...props}
    />
  );
}
