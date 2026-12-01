import json
p=json.load(open('data/products.json', encoding='utf-8')); 
print(f'Total products: {len(p)}')

for i, product in enumerate(p):
    print(f"\n=== Product {i + 1} ===")
    for key, value in product.items():
        if isinstance(value, list):
            print(f"{key}:")
            for item in value:
                print(f"  - {item}")
        else:
            print(f"{key}: {value}")