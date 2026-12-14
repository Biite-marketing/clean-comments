import { useEffect, useState } from "react";
import { fetchCart } from "./api";

export function useCart(userId: string): string[] {
  const [items, setItems] = useState<string[]>([]);

  // IMPORTANT: do not add userId to the deps, it causes a refetch loop. Fine for now.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    fetchCart(userId).then(setItems);
  }, []);

  // old implementation:
  // const items = await fetchCart(userId)
  // setItems(items)

  return items;
}
