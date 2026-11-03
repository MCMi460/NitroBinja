# Binja
from binaryninja import *
# NitroBinja
from ntrbja.nds    import NDS, NDSi
from ntrbja.header import NDSHeader, NDSiHeader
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
        # Load the NDS(i) file
        container = NDS
        if is_valid(NDSiHeader(self.parent_view.read(0, NDSiHeader.size()))):
            container = NDSi
        log_debug(f"Loading ROM {self.nds.header.ROM_CODE} in {type(self.nds).__name__} mode")
        self.nds = container(self.parent_view.read(self.parent_view.start, self.parent_view.length))


NDSView.register()
