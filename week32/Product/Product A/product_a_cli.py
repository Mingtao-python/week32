from __future__ import annotations

import argparse
import json

from product_a.database import AIProductDatabase


def main():
    parser = argparse.ArgumentParser(description="Week 32 AI Database System")
    parser.add_argument("--database", default="product.db")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("seed")

    create_tenant = sub.add_parser("create-tenant")
    create_tenant.add_argument("name")

    create_user = sub.add_parser("create-user")
    create_user.add_argument("tenant_id", type=int)
    create_user.add_argument("name")

    create_doc = sub.add_parser("create-document")
    create_doc.add_argument("tenant_id", type=int)
    create_doc.add_argument("owner_id", type=int)
    create_doc.add_argument("title")
    create_doc.add_argument("content")
    create_doc.add_argument("category")
    create_doc.add_argument("--vector", default="[1,0,0]")

    search = sub.add_parser("search")
    search.add_argument("tenant_id", type=int)
    search.add_argument("--category")
    search.add_argument("--vector", default="[1,0,0]")
    search.add_argument("--k", type=int, default=5)

    sub.add_parser("list").add_argument("tenant_id", type=int)

    backup = sub.add_parser("backup")
    backup.add_argument("destination")

    restore = sub.add_parser("restore")
    restore.add_argument("source")

    demo = sub.add_parser("demo")
    demo.add_argument("--database", dest="demo_database", default=":memory:")

    args = parser.parse_args()
    if args.command == "demo":
        with AIProductDatabase(args.demo_database, seed=True) as db:
            tenants = list(db.connection.execute("SELECT tenant_id,name FROM tenants"))
            tenant_id = tenants[0]["tenant_id"]
            print(json.dumps({"tenant": dict(tenants[0]), "documents": [
                dict(row) for row in db.list_documents(tenant_id)
            ], "search": db.semantic_search(
                tenant_id, [1.0, 0.0, 0.0], k=2
            )}, ensure_ascii=False, indent=2))
            print("Restart persistence: reopen with the same --database path")
        return

    with AIProductDatabase(args.database) as db:
        if args.command == "seed":
            db.seed()
            print("Synthetic data seeded")
        elif args.command == "create-tenant":
            print(db.create_tenant(args.name))
        elif args.command == "create-user":
            print(db.create_user(args.tenant_id, args.name))
        elif args.command == "create-document":
            print(db.create_document(
                args.tenant_id, args.owner_id, args.title,
                args.content, args.category, json.loads(args.vector),
            ))
        elif args.command == "search":
            print(json.dumps(db.semantic_search(
                args.tenant_id, json.loads(args.vector), args.k, args.category
            ), ensure_ascii=False, indent=2))
        elif args.command == "list":
            print(json.dumps([dict(row) for row in db.list_documents(args.tenant_id)],
                             ensure_ascii=False, indent=2))
        elif args.command == "backup":
            db.backup(args.destination)
            print(args.destination)
        elif args.command == "restore":
            db.restore(args.source)
            print(args.source)


if __name__ == "__main__":
    main()
