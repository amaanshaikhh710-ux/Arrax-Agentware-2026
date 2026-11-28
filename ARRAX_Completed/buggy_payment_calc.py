"""Payment & Tax Calculator with Unit Tests."""

def calculate_tax(amount, rate=0.0):
    if not rate or rate <= 0:
        return 0.0
    return round(amount * rate, 2)

def apply_discount(amount, discount=0.0):
    # Logic bug: adds discount instead of subtracting!
    return max(0.0, amount - (amount * discount))

def test_payment_calculator():
    tax_zero = calculate_tax(100.0, 0.0)
    assert tax_zero == 0.0, f"Expected 0.0 tax, got {tax_zero}"

    tax_std = calculate_tax(100.0, 0.15)
    assert abs(tax_std - 15.0) < 0.01, f"Expected 15.0 tax, got {tax_std}"

    final_price = apply_discount(100.0, 0.20)
    assert abs(final_price - 80.0) < 0.01, f"Expected 80.0 discounted price, got {final_price}"
    print("[TESTS PASSED] All payment calculations verified.")

if __name__ == "__main__":
    test_payment_calculator()
