
const TOKEN_PATTERN =
    /^[0-9a-f]{32}\.[0-9a-f]{64}$/;

const SCAN_INTERVAL_MS = 200;

const MAX_FRAME_SIZE = 800;


export function createQrScanner({
    onToken,
    onStart = () => {}
}) {
    const video =
        document.querySelector("#scannerVideo");

    const startButton =
        document.querySelector("#startCameraBtn");

    const stopButton =
        document.querySelector("#stopCameraBtn");

    const message =
        document.querySelector("#scannerMessage");


    // Frames stay in memory and are never uploaded.
    const canvas = document.createElement("canvas");

    const context = canvas.getContext("2d", {
        willReadFrequently: true
    });


    let stream = null;
    let timer = null;

    let active = false;
    let blocked = false;

    // Prevent a late camera permission response
    // from restarting a cancelled scanner.
    let generation = 0;


    const supported = Boolean(
        window.isSecureContext &&
        navigator.mediaDevices?.getUserMedia &&
        typeof globalThis.jsQR === "function" &&
        context
    );


    function updateControls() {
        startButton.disabled =
            !supported || active || blocked;

        stopButton.disabled = !active;
    }


    function stopTracks(mediaStream) {
        if (!mediaStream) {
            return;
        }

        for (const track of mediaStream.getTracks()) {
            track.stop();
        }
    }


    function stop(statusMessage) {
        generation += 1;
        active = false;

        if (timer !== null) {
            window.clearTimeout(timer);
            timer = null;
        }

        stopTracks(stream);
        stream = null;

        video.pause();
        video.srcObject = null;
        video.hidden = true;

        // Release the last captured image.
        canvas.width = 0;
        canvas.height = 0;

        if (typeof statusMessage === "string") {
            message.textContent = statusMessage;
        }

        updateControls();
    }


    function scanFrame(session) {
        if (!active || session !== generation) {
            return;
        }

        if (document.hidden) {
            stop("Camera stopped.");
            return;
        }

        try {
            if (
                video.readyState >= 2 &&
                video.videoWidth > 0 &&
                video.videoHeight > 0
            ) {
                const scale = Math.min(
                    1,
                    MAX_FRAME_SIZE /
                        Math.max(
                            video.videoWidth,
                            video.videoHeight
                        )
                );

                canvas.width = Math.max(
                    1,
                    Math.round(video.videoWidth * scale)
                );

                canvas.height = Math.max(
                    1,
                    Math.round(video.videoHeight * scale)
                );

                context.drawImage(
                    video,
                    0,
                    0,
                    canvas.width,
                    canvas.height
                );

                const image = context.getImageData(
                    0,
                    0,
                    canvas.width,
                    canvas.height
                );

                const code = globalThis.jsQR(
                    image.data,
                    image.width,
                    image.height,
                    {
                        inversionAttempts: "dontInvert"
                    }
                );

                if (code) {
                    const token = code.data.trim();

                    if (TOKEN_PATTERN.test(token)) {
                        stop(
                            "QR code captured. " +
                            "Select Verify slip to continue."
                        );

                        onToken(token);
                        return;
                    }

                    message.textContent =
                        "This is not a DNSC clearance token. " +
                        "Try another QR code.";
                }
            }

        } catch {
            stop(
                "Unable to scan the QR code. " +
                "Use manual token verification."
            );

            return;
        }

        timer = window.setTimeout(
            () => scanFrame(session),
            SCAN_INTERVAL_MS
        );
    }


    async function start() {
        if (!supported || active || blocked) {
            return;
        }

        const session = ++generation;

        active = true;
        updateControls();

        onStart();

        message.textContent =
            "Requesting camera permission...";

        try {
            const mediaStream =
                await navigator.mediaDevices.getUserMedia({
                    audio: false,
                    video: {
                        facingMode: {
                            ideal: "environment"
                        },
                        width: {
                            ideal: 1280
                        },
                        height: {
                            ideal: 720
                        }
                    }
                });

            if (
                !active ||
                session !== generation ||
                document.hidden
            ) {
                stopTracks(mediaStream);

                if (session === generation) {
                    stop("Camera stopped.");
                }

                return;
            }

            stream = mediaStream;

            for (const track of stream.getVideoTracks()) {
                track.addEventListener("ended", () => {
                    if (session === generation) {
                        stop(
                            "Camera disconnected. " +
                            "Use manual verification."
                        );
                    }
                });
            }

            video.srcObject = stream;
            video.hidden = false;

            await video.play();

            if (!active || session !== generation) {
                return;
            }

            message.textContent =
                "Position the student's QR code " +
                "in front of the camera.";

            scanFrame(session);

        } catch (error) {
            if (session !== generation) {
                return;
            }

            let statusMessage =
                "Unable to open the camera. " +
                "Use manual token verification.";

            if (error.name === "NotAllowedError") {
                statusMessage =
                    "Camera permission was denied. " +
                    "Use manual verification or allow camera access.";
            }

            if (error.name === "NotFoundError") {
                statusMessage =
                    "No camera was found. " +
                    "Use manual token verification.";
            }

            stop(statusMessage);
        }
    }


    startButton.addEventListener("click", start);

    stopButton.addEventListener("click", () => {
        stop("Camera stopped.");
    });


    // Release the camera on navigation.
    window.addEventListener("pagehide", () => {
        stop();
    });

    document.addEventListener("visibilitychange", () => {
        if (document.hidden) {
            stop("Camera stopped.");
        }
    });

    document
        .querySelector("#logoutBtn")
        ?.addEventListener("click", () => {
            stop();
        });


    if (!supported) {
        message.textContent =
            "Camera scanning is unavailable in this browser. " +
            "Use manual token verification.";
    }

    updateControls();


    return {
        stop,

        setBusy(value) {
            blocked = Boolean(value);

            if (blocked) {
                stop();
            }

            updateControls();
        }
    };
}
