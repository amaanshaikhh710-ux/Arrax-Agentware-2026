"""Password Strength Evaluator & Entropy Checker."""
import math
import re

def calculate_entropy(password: str) -> float:
    if not password:
        return 0.0
    pool = 0
    if re.search(r'[a-z]', password): pool += 26
    if re.search(r'[A-Z]', password): pool += 26
    if re.search(r'[0-9]', password): pool += 10
    if re.search(r'[^a-zA-Z0-9]', password): pool += 32
    return round(len(password) * math.log2(pool if pool > 0 else 1), 2)

def check_password_strength(password: str) -> dict:
    if not password:
        return {'strength': 'Empty', 'score': 0, 'entropy': 0.0, 'feedback': ['Password cannot be empty']}
    score = 0
    feedback = []
    if len(password) >= 8: score += 25
    else: feedback.append('Use at least 8 characters')
    if re.search(r'[A-Z]', password): score += 25
    else: feedback.append('Include at least one uppercase letter')
    if re.search(r'[0-9]', password): score += 25
    else: feedback.append('Include at least one digit')
    if re.search(r'[^a-zA-Z0-9]', password): score += 25
    else: feedback.append('Include special symbols')
    entropy = calculate_entropy(password)
    if score >= 100: label = 'Very Strong'
    elif score >= 75: label = 'Strong'
    elif score >= 50: label = 'Moderate'
    else: label = 'Weak'
    return {'strength': label, 'score': score, 'entropy': entropy, 'feedback': feedback}

if __name__ == "__main__":
    sample = 'P@ssw0rd2026!'
    print(f'Testing password: {sample}')
    print('Result:', check_password_strength(sample))
