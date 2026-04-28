import { useAppStore } from "../../store/appStore";

const SENTIMENT_STYLES: Record<string, string> = {
  positive: "bg-green-100 text-green-700",
  mixed: "bg-yellow-100 text-yellow-700",
  negative: "bg-red-100 text-red-700",
};

export function ReviewSummaryCard() {
  const review = useAppStore((s) => s.reviewSummary);

  if (!review) {
    return (
      <div className="flex items-center justify-center h-full text-gray-400">
        <div className="text-center">
          <p className="text-3xl mb-2">⭐</p>
          <p className="text-sm">
            Ask about product reviews to see a summary here.
          </p>
        </div>
      </div>
    );
  }

  const stars = "★".repeat(Math.round(review.average_rating)) +
    "☆".repeat(5 - Math.round(review.average_rating));

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-sm font-semibold text-gray-900">
          {review.product_name}
        </h2>
        <span
          className={`text-xs px-2 py-0.5 rounded-full ${
            SENTIMENT_STYLES[review.sentiment] || "bg-gray-100 text-gray-600"
          }`}
        >
          {review.sentiment}
        </span>
      </div>

      <div className="flex items-baseline gap-2 mb-3">
        <span className="text-2xl font-bold text-gray-900">
          {review.average_rating}
        </span>
        <span className="text-amber-500 text-lg">{stars}</span>
        <span className="text-xs text-gray-500">
          ({review.total_reviews} reviews)
        </span>
      </div>

      <div className="mb-4 space-y-1">
        {[5, 4, 3, 2, 1].map((star) => {
          const count = review.rating_distribution[star] || 0;
          const pct =
            review.total_reviews > 0
              ? (count / review.total_reviews) * 100
              : 0;
          return (
            <div key={star} className="flex items-center gap-2 text-xs">
              <span className="w-3 text-right text-gray-500">{star}</span>
              <span className="text-amber-500">★</span>
              <div className="flex-1 bg-gray-200 rounded-full h-1.5">
                <div
                  className="bg-amber-500 h-1.5 rounded-full"
                  style={{ width: `${pct}%` }}
                />
              </div>
              <span className="w-4 text-right text-gray-500">{count}</span>
            </div>
          );
        })}
      </div>

      {review.pros.length > 0 && (
        <div className="mb-3">
          <h3 className="text-xs font-semibold text-green-700 mb-1">Pros</h3>
          <ul className="space-y-0.5">
            {review.pros.map((pro, i) => (
              <li key={i} className="text-xs text-gray-700 flex items-start gap-1">
                <span className="text-green-500 mt-0.5">+</span>
                {pro}
              </li>
            ))}
          </ul>
        </div>
      )}

      {review.cons.length > 0 && (
        <div>
          <h3 className="text-xs font-semibold text-red-700 mb-1">Cons</h3>
          <ul className="space-y-0.5">
            {review.cons.map((con, i) => (
              <li key={i} className="text-xs text-gray-700 flex items-start gap-1">
                <span className="text-red-500 mt-0.5">-</span>
                {con}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
