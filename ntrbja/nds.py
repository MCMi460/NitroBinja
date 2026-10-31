from binaryninja import *

class NDSView(BinaryView):
    name = "NTR"
    long_name = "Nitro DS format (.nds)"

    @classmethod
    def is_valid_for_data(self, data:binaryview.BinaryView) -> bool:
        return True

    def __init__(self, bv:binaryview.BinaryView):
        super().__init__(parent_view=bv, file_metadata=bv.file)

NDSView.register()
