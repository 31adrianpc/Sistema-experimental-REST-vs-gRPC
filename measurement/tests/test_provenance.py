"""Pruebas de provenance sobre una salida de docker save y un app.jar sintéticos."""

import hashlib
import io
import json
import tarfile
import unittest
import zipfile

import provenance

BASE_DIGEST = "sha256:" + "4" * 64
REVISION = "e" * 40


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def oci_archive(with_attestation=True, dependencies=None):
    """Lo que devuelve docker save con el almacén de containerd: un índice con el manifiesto de la
    imagen y, si se pide, el de la atestación de procedencia."""
    blobs = {}

    def add(obj):
        data = json.dumps(obj).encode()
        blobs[digest(data)] = data
        return digest(data), len(data)

    layer = b"capa" * 1000
    blobs[digest(layer)] = layer
    image_manifest, image_size = add({"schemaVersion": 2, "layers": [{"digest": digest(layer)}]})
    manifests = [{"mediaType": "application/vnd.oci.image.manifest.v1+json",
                  "digest": image_manifest, "size": image_size,
                  "platform": {"architecture": "amd64", "os": "linux"}}]
    if with_attestation:
        if dependencies is None:
            dependencies = [
                {"uri": "pkg:docker/eclipse-temurin@21.0.12_8-jre?digest="
                        f"{BASE_DIGEST}&platform=linux%2Famd64",
                 "digest": {"sha256": BASE_DIGEST.split(":")[1]}},
                {"uri": "pkg:docker/maven@3.9.16-eclipse-temurin-21?platform=linux%2Famd64",
                 "digest": {"sha256": "5" * 64}}]
        statement, _ = add({"_type": "https://in-toto.io/Statement/v1",
                            "predicateType": "https://slsa.dev/provenance/v1",
                            "predicate": {
                                "buildDefinition": {"resolvedDependencies": dependencies},
                                "runDetails": {"metadata": {"buildkit_metadata": {
                                    "vcs": {"revision": REVISION}}}}}})
        attestation, size = add({"schemaVersion": 2, "layers": [{
            "mediaType": "application/vnd.in-toto+json", "digest": statement,
            "annotations": {"in-toto.io/predicate-type": "https://slsa.dev/provenance/v1"}}]})
        manifests.append({"digest": attestation, "size": size, "annotations": {
            "vnd.docker.reference.digest": image_manifest,
            "vnd.docker.reference.type": "attestation-manifest"}})
    index, size = add({"schemaVersion": 2, "manifests": manifests})
    top = json.dumps({"schemaVersion": 2, "manifests": [{"digest": index, "size": size}]})

    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as archive:
        for name, data in [(f"blobs/sha256/{d.split(':')[1]}", b) for d, b in blobs.items()] + [
                ("index.json", top.encode())]:
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    out.seek(0)
    return out, index


def app_tar(entries):
    """Salida de docker cp de /app/app.jar: un tar con app.jar, un zip con entries."""
    jar = io.BytesIO()
    with zipfile.ZipFile(jar, "w") as z:
        for name, data in entries.items():
            z.writestr(name, data)
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as archive:
        info = tarfile.TarInfo("app.jar")
        info.size = len(jar.getvalue())
        archive.addfile(info, io.BytesIO(jar.getvalue()))
    return out.getvalue()


class AttestationTest(unittest.TestCase):

    def test_reads_dependencies_and_revision(self):
        archive, index = oci_archive()
        info = provenance.parse_oci_archive(archive)
        self.assertEqual(info["index"], index)
        self.assertEqual(info["vcs_revision"], REVISION)
        uri, base = provenance.runtime_base(info["resolved_dependencies"])
        self.assertEqual(base, BASE_DIGEST)
        self.assertTrue(uri.startswith("pkg:docker/eclipse-temurin@21.0.12_8-jre"))

    def test_without_attestation_is_a_provenance_failure(self):
        archive, _ = oci_archive(with_attestation=False)
        with self.assertRaisesRegex(provenance.ProvenanceError, "atestación"):
            provenance.parse_oci_archive(archive)

    def test_base_must_be_unique(self):
        archive, _ = oci_archive(dependencies=[])
        info = provenance.parse_oci_archive(archive)
        with self.assertRaises(provenance.ProvenanceError):
            provenance.runtime_base(info["resolved_dependencies"])


class DomainSumTest(unittest.TestCase):

    def test_sum_of_the_domain_jar(self):
        domain = b"contenido del jar de domain"
        name, checksum = provenance.domain_sum_from_app_tar(app_tar({
            "BOOT-INF/lib/domain-1.0.0-SNAPSHOT.jar": domain,
            "BOOT-INF/lib/orchestrator-metrics-1.0.0-SNAPSHOT.jar": b"otro"}))
        self.assertEqual(name, "BOOT-INF/lib/domain-1.0.0-SNAPSHOT.jar")
        self.assertEqual(checksum, hashlib.sha256(domain).hexdigest())

    def test_missing_domain_jar(self):
        with self.assertRaises(provenance.ProvenanceError):
            provenance.domain_sum_from_app_tar(app_tar({"BOOT-INF/lib/otro.jar": b"x"}))


class NamesTest(unittest.TestCase):

    def test_image_names_are_compose_defaults(self):
        self.assertEqual(provenance.image_name("rest", "catalog-service"),
                         "scattergather-rest-catalog-service")
        self.assertEqual(provenance.image_name("grpc", "cgroup-reader"),
                         "scattergather-grpc-cgroup-reader")


if __name__ == "__main__":
    unittest.main()
