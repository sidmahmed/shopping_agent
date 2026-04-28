import type { Product } from "../../types";
import { ProductCard } from "./ProductCard";

interface Props {
  title: string;
  products: Product[];
}

export function ProductGrid({ title, products }: Props) {
  if (products.length === 0) return null;

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-sm font-semibold text-gray-900">{title}</h2>
        <span className="text-xs text-gray-500">
          {products.length} product{products.length !== 1 ? "s" : ""}
        </span>
      </div>
      <div className="grid grid-cols-2 lg:grid-cols-3 gap-3">
        {products.map((p) => (
          <ProductCard key={p.id} product={p} />
        ))}
      </div>
    </div>
  );
}
