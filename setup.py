from setuptools import find_packages, setup

with open("requirements.txt", "r") as infile:
    requirements = [
        line.strip()
        for line in infile
        if line.strip() and not line.lstrip().startswith("#")
    ]

with open("VERSION", "r") as infile:
    version = infile.read().strip()

with open("README.md", "r") as infile:
    long_description = infile.read()

setup(
    name="eero-dns-sync",
    version=version,
    author="Andrew Mickael",
    author_email="andrew.mickael@gmail.com",
    description="Sync Eero DHCP client list to AdGuard Home",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/bkushner1313/eero-dns-sync",
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    packages=find_packages(where="."),
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            # The project's own name (used by the Docker / unRAID entry-points).
            "eero-sync=eero_dns_sync.main:cli",
            # Legacy name kept for backwards compatibility.
            "eag-sync=eero_dns_sync.__main__:cli",
            # Finance Manager CLI
            "finance-manager=finance_manager.finance_manager:cli",
        ],
    },
    python_requires=">=3.8",
    include_package_data=True,
)
