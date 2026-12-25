# Binja
from binaryninja    import *
from binaryninjaui  import *
# NitroBinja
from .workshop      import NDSWorkshop
from .module        import Module
from ..nitro.nds    import NDS, NDSi
from ..nitro.header import NDSHeader, NDSiHeader
from ..types        import is_valid
# Python
from pathlib        import Path

def open_views() -> None:
    # Require NDSWorkshop.INSTANCE to be initialized
    assert NDSWorkshop.INSTANCE is not None

    # Collect the UIContext
    ctx = UIContext.activeContext()
    assert ctx is not None

    # Create views to the window
    for idx in NDSWorkshop.INSTANCE.view_backlog:
        path = NDSWorkshop.INSTANCE.paths[idx]
        
        # Check if target view is already loaded
        found = False
        for view in NDSWorkshop.INSTANCE.views:
            if path.resolve() == Path(view.file.original_filename).resolve():
                for tab in ctx.getTabs():
                    frame = ctx.getViewFrameForTab(tab)
                    if frame:
                        view_type = next(
                            ( vType for vType in frame.getAvailableTypes()
                            if vType.endswith(BinaryViewType["NTRM"].name) ),
                            None
                        )
                        if view_type is not None:
                            match_view = frame.getViewForType(view_type)
                            if match_view is not None and match_view.getData() == view:
                                found = True
                                ctx.activateTab(tab)
                                break
                if not found:
                    NDSWorkshop.INSTANCE.detach_view(view)
                break
        # Otherwise load the view
        if not found:
            ctx.openFilename(str(path))

    # Clear the view backlist
    NDSWorkshop.INSTANCE.view_backlog.clear()

class NitroModuleView(BinaryView):
    name = "NTRM"
    long_name = "Nitro DS Module format (.ntrm)"

    @classmethod
    def is_valid_for_data(cls, data:binaryview.BinaryView) -> bool:
        return is_valid(Module.Header(data.read(data.start, Module.Header.size())))

    def __init__(self, bv:binaryview.BinaryView) -> None:
        super().__init__(parent_view=bv, file_metadata=bv.file)

    @staticmethod
    def _extrapolate_name(module:Module) -> str:
        if module.id == 0xFFFFFFFF:
            return module.cpu.name
        return "OVL%d_%03d" % (module.cpu.value * 2 + 7, module.id)

    def init(self) -> bool:
        self.module = Module(self.parent_view.read(self.parent_view.start, self.parent_view.length))
        self.m_name = self._extrapolate_name(self.module)

        # Assign the BinaryView standards
        self.arch     = Architecture["armv7"]
        self.platform = self.arch.standalone_platform

        # Add spaces to memory map
        log_debug("Adding regions to memory map...")
        with self.file.undoable_transaction():
            # Add code
            self.memory_map.add_memory_region(
                self.m_name,
                self.module.ram,
                bytes(self.module.data),
                SegmentFlag.SegmentReadable | SegmentFlag.SegmentExecutable
            )
            # Add BSS
            if self.module.bss > 0:
                self.memory_map.add_memory_region(
                    "%s_BSS" % self.m_name,
                    self.module.ram + len(self.module.data),
                    None,
                    SegmentFlag.SegmentReadable | SegmentFlag.SegmentWritable,
                    0,
                    self.module.bss
                )
                self.add_user_section(
                    "BSS",
                    self.module.ram + len(self.module.data),
                    self.module.bss,
                    SectionSemantics.ReadWriteDataSectionSemantics
                )

        log_debug("NTRM %s load finished" % self.m_name)
        return True

    def perform_get_entry_point(self) -> int:
        if is_valid(getattr(self, "module", None)):
            return self.module.entry
        return -1

    def perform_get_address_size(self) -> int:
        return 4

def nitro_load_callback(view:BinaryView):
    # Guard NTR callbacks
    if view.view_type != "NTRM": return

    # Check if module belongs to an existing workshop
    path = Path(view.file.original_filename)
    assert path.is_file()
    if path.stem.startswith("ARM"):
        path = path.parent
    elif path.stem.startswith("OVL"):
        if path.parent.name == "overlays":
            path = path.parent.parent
    if not path.is_dir(): return
    if not (path / "workshop.json").is_file(): return

    # Workshop initialization branch
    if NDSWorkshop.INSTANCE is None:
        # Load the workshop and set the static variable
        NDSWorkshop.INSTANCE = NDSWorkshop.load_workshop(path)
        log_debug("Loaded NDSWorkshop from module path")
    else:
        if path.resolve() == NDSWorkshop.INSTANCE.path:
            NDSWorkshop.INSTANCE.attach_view(view)
            log_debug("Attached new view to existing NDSWorkshop")
        else:
            log_warning("New module loaded is not a member of the current NDSWorkshop")

class NotificationListener(UIContextNotification):
    def __init__(self) -> None:
        UIContextNotification.__init__(self)
        UIContext.registerNotification(self)

    def __del__(self) -> None:
        UIContext.unregisterNotification(self)

    def OnBeforeCloseFile(self, context:UIContext, file:FileContext, frame:ViewFrame) -> bool:
        if frame:
            view = frame.getCurrentBinaryView()
            workshop = NDSWorkshop.INSTANCE
            if view is not None and view.view_type == "NTRM" and workshop is not None:
                workshop.detach_view(view)
                if len(workshop.views) == 0:
                    log_debug("Closing NDSWorkshop")
                    workshop.close()
        return True
