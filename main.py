"""Open the editable long-form example in the control gallery."""
import tkwebui as ui
from gallery import Demo


if __name__ == '__main__':
    ui.enable_dpi_awareness()
    Demo('rows').mainloop()
