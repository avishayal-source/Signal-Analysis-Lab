"""Three-block chain: generator → distortion pass-through → analyzer input."""

from __future__ import annotations

from signal_lab.distortion import pass_through
from signal_lab.generator import generate_from_parameters
from signal_lab.parameters import GeneratorParameters
from signal_lab.signal_record import SignalRecord


def run_chain(params: GeneratorParameters) -> SignalRecord:
    """Recompute the chain from the generator forward.

    Step 1 analyzer input is the pass-through output, identical to the generator
    sequence. Computation stays on the caller thread.
    """
    generated = generate_from_parameters(params)
    return pass_through(generated)
