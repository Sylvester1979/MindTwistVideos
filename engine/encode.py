"""Frames -> x264 with the right colours. Until ep10 the files went out as BT.601 without a tag; YouTube reads an untagged file as
BT.709 and the red of the cross came out orange (measured 22/12: 179/52/40 instead of 170/40/44). Every encode uses this from now on.
  with Writer('c0.mp4') as w: w.write(frame)            # BGR uint8, chunks: crf 14
TAGS / VF: the same arguments for shell scripts (tools/final.sh)."""
import subprocess, os
VF = 'scale=out_color_matrix=bt709:out_range=tv'
TAGS = ['-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']


class Writer:
    def __init__(s, out, w=1080, h=1920, fps=30, crf=14, preset='veryfast', extra=()):
        s.out, s.tmp = out, out.replace('.mp4', '.part.mp4')
        s.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                                '-vf', VF, '-c:v', 'libx264', '-preset', preset, '-crf', str(crf), *extra, *TAGS, s.tmp], stdin=subprocess.PIPE)

    def write(s, frame): s.p.stdin.write(frame.tobytes())
    def __enter__(s): return s

    def __exit__(s, et, ev, tb):
        s.p.stdin.close()
        if s.p.wait() == 0 and et is None: os.rename(s.tmp, s.out)      # a chunk with its final name is a finished chunk
        elif et is None: raise RuntimeError(f'ffmpeg failed: {s.out}')
