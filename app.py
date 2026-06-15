import tkinter as tk
from threading import Thread, Event

from radio import Radio


DEFAULT_RESULTS_TEXT = ""
INITIALIZING_RESULTS_TEXT = "Initializing radio..."
LISTENING_RESULTS_TEXT = "Listening to radio. Press again to cancel."


def run_app():
    stop_event = None

    def on_press():
        nonlocal stop_event

        if stop_event:
            stop_event.set()
            stop_event = None
            result_label.config(text=DEFAULT_RESULTS_TEXT)

        else:
            result_label.config(text=LISTENING_RESULTS_TEXT)
            
            stop_event = Event()
            shazam_radio = Radio(fsps=2 * 256 * 256 * 16,
                                 faudiosps=48_000,
                                 fc=float(frequency_entry.get()) * 1_000_000,
                                 fcutoff=100_000,
                                 Tmax=1)

            def on_update(status):
                print("UPDATING", status)
                if type(status) == str:
                    result_label.config(text=f"THE SONG WAS {status}!")
                else:
                    result_label.config(text=f"Unable to recognize song. Retrying with longer sample.")

            def init():
                shazam_radio.start(stop_event, on_update)

            Thread(target=init).start()

    window = tk.Tk()
    window.title("Radio SHAZAM!")
    description = tk.Label(text="Press SHAZAM to listen to the radio and see what song is playing.",
                           foreground="white",
                           background="blue",
                           font=("Arial", 24, "bold"))
    description.pack()

    frequency_label = tk.Label(text="Center Frequency: ")
    frequency_label.pack()
    
    frequency_entry = tk.Entry(width=100)
    frequency_entry.insert(tk.END, "92.5")
    frequency_entry.pack()

    shazam_image = tk.PhotoImage(file=r".\shazam.png")
    shazam_button = tk.Button(text="SHAZAM!", image=shazam_image, command=on_press)
    shazam_button.pack()

    result_label = tk.Label(text="", font=("Arial", 18))
    result_label.pack()

    window.mainloop()


if __name__ == "__main__":
    run_app()