from __future__ import annotations

import argparse
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def generate_key_pair(output_directory: Path, *, force: bool = False) -> tuple[Path, Path]:
    private_path = output_directory / "jwt-private.pem"
    public_path = output_directory / "jwt-public.pem"
    if not force and (private_path.exists() or public_path.exists()):
        raise FileExistsError("As chaves já existem. Use --force para substituí-las.")

    output_directory.mkdir(parents=True, exist_ok=True)
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    private_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    public_path.write_bytes(
        private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    return private_path, public_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera o par de chaves RS256 para desenvolvimento.")
    parser.add_argument("--output", type=Path, default=Path("secrets"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    private_path, public_path = generate_key_pair(args.output, force=args.force)
    print(f"Chave privada criada em {private_path}")
    print(f"Chave pública criada em {public_path}")


if __name__ == "__main__":
    main()
