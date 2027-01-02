import type { ReactNode } from "react";
import { Link } from "react-router";

type Props = { to: string; children: ReactNode };

export const TextLink = ({ to, children }: Props) => (
  <Link to={to} className="font-semibold text-brand hover:text-brand-dark hover:underline">
    {children}
  </Link>
);

export const BackLink = ({ to, children }: Props) => (
  <Link to={to} className="self-start font-medium text-brand">
    ← {children}
  </Link>
);
