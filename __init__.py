# Binja
from binaryninja import *
# NitroBinja
from ntrbja.nds    import NDS
from ntrbja.header import NDSHeader
from ntrbja.types  import is_valid

class NDSView(BinaryView):
    name = "NTR"
    long_name = "Nitro DS format (.nds)"

    @classmethod
    def is_valid_for_data(self, data:binaryview.BinaryView) -> bool:
        return is_valid(NDSHeader(data.read(0, NDSHeader.size())))

    def __init__(self, bv:binaryview.BinaryView) -> None:
        super().__init__(parent_view=bv, file_metadata=bv.file)

    def init(self) -> None:
        self.header = NDSHeader(self.parent_view.read(0, NDSHeader.size()))
        assert is_valid(self.header)

NDSView.register()
