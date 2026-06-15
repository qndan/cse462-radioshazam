import sys
import numpy as np
import librosa
import sounddevice as sd
from rtlsdr import RtlSdr

from queue import Queue
from threading import Thread, Event
from radioshazam.fingerprint import SAMPLE_RATE as FINGERPRINT_SPS
from radioshazam.recognize import recognize_audio


# np.set_options(precision=2)


def bandpassmask(N,fsps,fcutoff):
    fcutoff_n = fcutoff / fsps # fcutoff, normalized

    pbfw = round(2*fcutoff_n*N)
    sbw = int((N-pbfw)/2)
    #print("N= ", N, " fsps= ",fsps, " fcutoff=", fcutoff, " fcutoff_n= ",fcutoff_n," pbfw= ", pbfw, " sbw= ", sbw)
    res = np.concatenate((np.zeros(sbw),np.ones(pbfw),np.zeros(sbw)))
    #print("total= ",pbfw+sbw+sbw)
    return(res)


class Radio():
    def __init__(self, fsps: int, faudiosps: int, fc: int, fcutoff: int, Tmax: int):
        self.fsps = fsps
        self.faudiosps = faudiosps
        self.fc = fc
        self.fcutoff = fcutoff

        self.dt = 1.0 / fsps
        self.nyquist = fsps / 2.0
        
        self.Tmax = Tmax

        self.N = round(fsps * Tmax)

    def setup_sdr(self, sdr):
        sdr.sample_rate = self.fsps
        sdr.center_freq = self.fc

        sdr.gain = 42.0
        
        print("We are using ")
        print("Gain (0==auto)  : ", sdr.gain)
        print("Sample Rate     : ", sdr.sample_rate)
        print("Center frequency: ", sdr.center_freq)
    
    def fm_demod(self, samples: np.ndarray) -> np.ndarray:
        N = len(samples)
        spectrum = np.fft.fftshift(np.fft.fft(samples))
        
        bpm = bandpassmask(N,self.fsps,self.fcutoff) # create the bandpass mask
        filteredspectrum = spectrum * bpm
        filteredsignal = np.fft.ifft(np.fft.fftshift(filteredspectrum))

        # find dtheta/dt
        theta = np.arctan2(filteredsignal.imag,filteredsignal.real)

        # squelch
        abssignal = np.abs(filteredsignal)
        meanabssignal = np.mean(abssignal)
        squelchthresh = (meanabssignal/3.0)
        thetasquelched = np.where(abssignal < squelchthresh, 0.0, theta)
        
        derivthetap0 = np.convolve([1,-1],thetasquelched,'same')
        derivthetapp = np.convolve([1,-1],(thetasquelched+np.pi) % (2*np.pi),'same')

        derivtheta = np.zeros(len(derivthetap0))
        derivtheta = np.where(derivthetap0<derivthetapp, derivthetap0, derivthetapp)

        spikethresh = 2
        # First let's look in detail at the first few spikes
        # and the last spikes
        cdtheta = derivtheta # Cleaned derivative of theta
        for i in range(1,len(derivtheta)-1):
            if (abs(derivtheta[i])>spikethresh):
                cdtheta[i] = (derivtheta[i-1]+derivtheta[i+1])/2.0

        # downsample

        dsf = round(self.fsps/self.faudiosps) # round(1048576/48000)=22
        boxcar = np.ones(dsf) / dsf
        dscdtheta = np.convolve(cdtheta, boxcar)[::dsf]
        #print("Length before downsampling: ",len(cdtheta))
        #print("Length after downsampling : ",len(dscdtheta))

        return dscdtheta

    def start(self, stop_event: Event, on_update):
        sdr = RtlSdr()

        self.setup_sdr(sdr)

        samples_queue = Queue(maxsize=10)
        recognize_queue = Queue(maxsize=10)
        demod_queue = Queue(maxsize=10)

        # get ahead a little bit
        samples_queue.put(sdr.read_samples(self.N))

        def sampler():
            while not stop_event.is_set():
                got = sdr.read_samples(self.N)
                samples_queue.put(got)

        def demoder():
            while not stop_event.is_set():
                samples = samples_queue.get()
                audio = self.fm_demod(samples)
                recognize_queue.put(5*audio.copy())
                demod_queue.put(audio)

        stream = sd.OutputStream(samplerate=self.faudiosps, channels=1)
        def player():
            while not stop_event.is_set():
                audio = demod_queue.get()
                stream.write(10*audio.astype(np.float32))

        def recognizer():
            next_t = 5
            t = 0
            full_audio = []
            while not stop_event.is_set():
                full_audio.append(recognize_queue.get())
                t += self.Tmax

                print(t, next_t)

                if t >= next_t:
                    next_t += 5

                    # try seeing if it matches
                    dsf = round(self.fsps / self.faudiosps)
                    true_audio_sr = self.fsps / dsf
                    concat = np.concatenate(full_audio)
                    song = recognize_audio(librosa.resample(concat, orig_sr=true_audio_sr, target_sr=FINGERPRINT_SPS))
                    print("got", song)
                    sys.stdout.flush()
                    on_update(song)

                    # reset
                    if t % 10 == 0:
                        full_audio = []
    
        sampler_thread = Thread(target=sampler)
        demoder_thread = Thread(target=demoder)
        player_thread = Thread(target=player)
        recognizer_thread = Thread(target=recognizer)

        sampler_thread.start()
        demoder_thread.start()
        player_thread.start()
        recognizer_thread.start()

        with stream:
            recognizer_thread.join()
            player_thread.join()
            demoder_thread.join()
            sampler_thread.join()

            sdr.close()    