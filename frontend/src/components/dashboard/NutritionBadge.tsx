export function NutritionBadge({ score }: { score: number }) {
  let color: string;
  if (score >= 70) {
    color = "bg-green-500";
  } else if (score >= 40) {
    color = "bg-yellow-500";
  } else {
    color = "bg-red-500";
  }

  return (
    <div
      className={`${color} w-7 h-7 rounded-full flex items-center justify-center`}
      title={`Health score: ${score}/100`}
    >
      <span className="text-white text-[10px] font-bold">{Math.round(score)}</span>
    </div>
  );
}
