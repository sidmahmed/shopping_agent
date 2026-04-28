interface Props {
  current: number;
  budget: number;
}

export function BudgetMeter({ current, budget }: Props) {
  const pct = Math.min((current / budget) * 100, 100);
  let color: string;
  if (pct < 75) {
    color = "bg-green-500";
  } else if (pct < 90) {
    color = "bg-yellow-500";
  } else {
    color = "bg-red-500";
  }

  return (
    <div>
      <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
        <span>Budget</span>
        <span>
          ${current.toFixed(2)} / ${budget.toFixed(2)}
        </span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2">
        <div
          className={`${color} h-2 rounded-full transition-all`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
