// HACK: retry 3 times and swallow errors because the cart service is flaky, fine for now
export async function fetchCart(userId: string): Promise<string[]> {
  for (let i = 0; i < 3; i++) { // loop 3 times
    try {
      const res = await fetch(`https://api.example.com/carts/${userId}`);
      return await res.json();
    } catch (e) {
      // ignore
    }
  }
  return [];
}
