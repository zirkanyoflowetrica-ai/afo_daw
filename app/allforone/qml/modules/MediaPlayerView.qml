import QtQuick
import QtMultimedia

// Reproductor de MediaBox (aparte: si falta QtMultimedia, solo falla esto)
Item {
    readonly property bool playing: mp.playbackState === MediaPlayer.PlayingState
    readonly property real duration: mp.duration
    readonly property real position: mp.position
    readonly property string error: mp.errorString
    function setSource(u) { mp.source = u }
    function play() { mp.play() }
    function stop() { mp.stop() }
    function toggle() { if (playing) mp.pause(); else mp.play() }
    function seek(ms) { mp.position = ms }
    MediaPlayer { id: mp; videoOutput: vo; audioOutput: AudioOutput {} }
    VideoOutput { id: vo; anchors.fill: parent; fillMode: VideoOutput.PreserveAspectFit }
}
