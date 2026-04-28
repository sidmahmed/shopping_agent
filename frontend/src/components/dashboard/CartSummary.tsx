import { useAppStore } from "../../store/appStore";
import { useChat } from "../../hooks/useChat";

export function CartSummary() {
  const cart = useAppStore((s) => s.cart);
  const { sendMessage } = useChat();

  if (!cart || cart.items.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-gray-400">
        <div className="text-center">
          <p className="text-3xl mb-2">🛒</p>
          <p className="text-sm">Your cart is empty. Start shopping!</p>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left">
              <th className="pb-2 font-medium text-gray-600">Product</th>
              <th className="pb-2 font-medium text-gray-600 text-center">Qty</th>
              <th className="pb-2 font-medium text-gray-600 text-right">Price</th>
              <th className="pb-2 font-medium text-gray-600 text-right">Total</th>
              <th className="pb-2 w-8"></th>
            </tr>
          </thead>
          <tbody>
            {cart.items.map((item) => (
              <tr key={item.product_id} className="border-b border-gray-100">
                <td className="py-2 text-gray-900">{item.product_name}</td>
                <td className="py-2 text-center">
                  <div className="flex items-center justify-center gap-1">
                    <button
                      onClick={() =>
                        sendMessage(
                          `Change quantity of ${item.product_name} to ${Math.max(0, item.quantity - 1)}`
                        )
                      }
                      className="w-5 h-5 text-xs bg-gray-200 rounded hover:bg-gray-300"
                    >
                      -
                    </button>
                    <span className="w-6 text-center">{item.quantity}</span>
                    <button
                      onClick={() =>
                        sendMessage(
                          `Add 1 more ${item.product_name} to my cart`
                        )
                      }
                      className="w-5 h-5 text-xs bg-gray-200 rounded hover:bg-gray-300"
                    >
                      +
                    </button>
                  </div>
                </td>
                <td className="py-2 text-right text-gray-500">
                  ${item.unit_price.toFixed(2)}
                </td>
                <td className="py-2 text-right font-medium">
                  ${item.line_total.toFixed(2)}
                </td>
                <td className="py-2 text-right">
                  <button
                    onClick={() =>
                      sendMessage(`Remove ${item.product_name} from my cart`)
                    }
                    className="text-red-400 hover:text-red-600 text-xs"
                    title="Remove"
                  >
                    x
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-4 pt-3 border-t border-gray-200 flex items-center justify-between">
        <span className="text-sm text-gray-500">
          {cart.total_items} item{cart.total_items !== 1 ? "s" : ""}
        </span>
        <span className="text-lg font-semibold text-gray-900">
          Subtotal: ${cart.subtotal.toFixed(2)}
        </span>
      </div>
    </div>
  );
}
