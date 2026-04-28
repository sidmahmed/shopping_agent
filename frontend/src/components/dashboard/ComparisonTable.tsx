import { useAppStore } from "../../store/appStore";

export function ComparisonTable() {
  const comparison = useAppStore((s) => s.comparison);

  if (!comparison) return null;

  const attrs = [
    { key: "price", label: "Price", format: (v: number) => `$${v.toFixed(2)}`, best: "low" },
    { key: "calories_per_serving", label: "Calories", format: (v: number | null) => v != null ? `${v}` : "N/A", best: "low" },
    { key: "protein_g", label: "Protein", format: (v: number | null) => v != null ? `${v}g` : "N/A", best: "high" },
    { key: "fat_g", label: "Fat", format: (v: number | null) => v != null ? `${v}g` : "N/A", best: "low" },
    { key: "health_score", label: "Health Score", format: (v: number | null) => v != null ? `${Math.round(v)}/100` : "N/A", best: "high" },
    { key: "average_rating", label: "Rating", format: (v: number | undefined) => v ? `${v}/5` : "N/A", best: "high" },
  ] as const;

  return (
    <div>
      <h2 className="text-sm font-semibold text-gray-900 mb-2">
        Product Comparison
      </h2>

      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-gray-200">
              <th className="py-2 text-left font-medium text-gray-500 w-24">
                Attribute
              </th>
              {comparison.products.map((p) => (
                <th key={p.id} className="py-2 text-center font-medium text-gray-900">
                  {p.name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {attrs.map(({ key, label, format, best }) => {
              const values = comparison.products.map(
                (p) => (p as unknown as Record<string, unknown>)[key] as number | null | undefined
              );
              const numVals = values.filter((v): v is number => v != null);
              const bestVal =
                best === "low" ? Math.min(...numVals) : Math.max(...numVals);

              return (
                <tr key={key} className="border-b border-gray-50">
                  <td className="py-1.5 text-gray-500">{label}</td>
                  {comparison.products.map((p, i) => {
                    const val = values[i];
                    const isBest = val === bestVal && numVals.length > 1;
                    return (
                      <td
                        key={p.id}
                        className={`py-1.5 text-center ${
                          isBest ? "text-green-700 font-semibold" : "text-gray-700"
                        }`}
                      >
                        {format(val as never)}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="mt-3 p-2 bg-blue-50 rounded text-xs text-blue-800">
        {comparison.verdict}
      </div>
    </div>
  );
}
