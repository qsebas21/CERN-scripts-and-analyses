"""The single place that configures the Gaudi application and event store.

This is the only module that imports the LHCb stack. It is intentionally kept
free of analysis logic so the rest of the package stays importable and testable
without Gaudi. When the real ``.sim`` arrives, only the ``input_file`` argument
passed by the caller changes.
"""

import GaudiPython as GP
from Configurables import (
    ApplicationMgr,
    EventDataSvc,
    EventPersistencySvc,
    EventSelector,
    Gaudi__RootCnvSvc,
    MessageSvc,
)


def configure_gaudi(input_file, *, print_freq=1, output_level=3):
    """Configure Gaudi to read ``input_file`` and return ``(appMgr, evt)``."""
    app = ApplicationMgr()
    app.ExtSvc.append("Gaudi::IODataManager/IODataManager")
    app.ExtSvc.append("Gaudi::RootCnvSvc/RootCnvSvc")

    EventDataSvc().RootCLID = 1
    EventDataSvc().EnableFaultHandler = True

    root = Gaudi__RootCnvSvc("RootCnvSvc")
    root.CacheBranches = ["/Event/MC/*"]
    root.VetoBranches = []
    EventPersistencySvc().CnvServices.append(root)

    EventSelector().Input = [
        f"DATA='PFN:{input_file}' SVC='Gaudi::RootEvtSelector'"
    ]
    EventSelector().PrintFreq = print_freq
    MessageSvc().OutputLevel = output_level

    app_mgr = GP.AppMgr()
    return app_mgr, app_mgr.evtsvc()
