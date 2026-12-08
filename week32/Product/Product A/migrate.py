import argparse

from product_a.database import AIProductDatabase


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", default="product.db")
    parser.add_argument("--seed", action="store_true")
    args = parser.parse_args()
    with AIProductDatabase(args.database, seed=args.seed):
        print(f"Schema ready: {args.database}")


if __name__ == "__main__":
    main()
