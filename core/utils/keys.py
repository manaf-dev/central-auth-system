import os
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa

BASE_DIR = Path(__file__).resolve().parent.parent.parent
RSA = "RSA"
ALGORITHMS = [RSA]


class KeyManager:
    """
    Class for managing public-private key pairs and signing/verifying data
    using the keys.
    """

    def __init__(self):
        self.private: ec.EllipticCurvePrivateKey | rsa.RSAPrivateKey = None
        self.public: ec.EllipticCurvePublicKey | rsa.RSAPublicKey = None

    def generate(self, algorithm: str = RSA):
        """Generate a public-private key pair using either RSA"""
        self._unsupported_algorithm(algorithm)
        return self._generate_rsa()

    def generate_root_keys(self):
        """
        Generate a one time only public-private key pair for the CA
        """
        # TODO: If the file exists with a key data, do not overwrite it
        self.generate()
        with open(os.path.join(BASE_DIR, "private_key.pem"), "wb") as private_file:
            private_file.write(self._private_key_bytes(self.private))
        with open(os.path.join(BASE_DIR, "public_key.pem"), "wb") as public_file:
            public_file.write(self._public_key_bytes(self.public))

    def _generate_rsa(self):
        """
        Generate public-private key pair using the Rivest, Shamir, and Adleman algorithm.
        Public exponent: 65537
        Key size: 3072 - Recommended for long-term security
        """
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        public_key = private_key.public_key()
        self.public, self.private = public_key, private_key
        return public_key, private_key

    def _unsupported_algorithm(self, algorithm: str):
        """Raise value error for unsupported alogrithms"""
        if algorithm.upper() not in ALGORITHMS:
            raise ValueError("Public key cryptography algorithm not supported")

    def _invalid_key_type(self):
        raise ValueError("Invalid key type")

    def _private_key_bytes(
        self, private_key: ec.EllipticCurvePrivateKey | rsa.RSAPrivateKey
    ):
        if isinstance(private_key, ec.EllipticCurvePrivateKey):
            return private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
        elif isinstance(private_key, rsa.RSAPrivateKey):
            return private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
        else:
            self._invalid_key_type()

    def _public_key_bytes(
        self, public_key: ec.EllipticCurvePublicKey | rsa.RSAPublicKey
    ):
        if isinstance(public_key, ec.EllipticCurvePublicKey):
            return public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
        elif isinstance(public_key, rsa.RSAPublicKey):
            return public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
        else:
            self._invalid_key_type()
