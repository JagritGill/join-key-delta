# Attribution

Original implementation, synthetic examples, tests and documentation were created
with AI assistance and use [MIT](LICENSE). No comparator implementation, fixture,
asset or third-party snippet is copied or vendored. No previous project's
substantive code is copied. Count multiplication and key refinement are established
concepts; [related work](docs/related-work.md) credits overlapping public tools.

Runtime and tests use CPython's standard library, including csv, dataclasses,
argparse, JSON and unittest. CPython retains its [PSF license and incorporated
software notices](https://docs.python.org/3/license.html). No third-party Python
package is required, bundled or installed; project MIT does not relicense Python.

Configured CI uses separately supplied MIT-licensed actions:

- [actions/checkout v7.0.1 license](https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/LICENSE)
- [actions/setup-python v6 license](https://github.com/actions/setup-python/blob/ece7cb06caefa5fff74198d8649806c4678c61a1/LICENSE)

Pins and license references follow a previously verified workflow. They are not
vendored project source. Remote CI execution must be checked separately; a workflow
file is not a claim of a passing run. No paid service or comparator package is used.
