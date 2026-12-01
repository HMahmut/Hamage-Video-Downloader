#!/usr/bin/env bash
set -euo pipefail
# Fixed portable root: C:\HamageFFBuild. No global PATH changes.
export PATH=/ucrt64/bin:/usr/bin
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1795818379
export CC=gcc CXX=g++ AR=ar RANLIB=ranlib
export CFLAGS='-O2 -g0 -std=gnu17 -fno-ident -ffile-prefix-map=C:/HamageFFBuild=/build/hamage'
export CXXFLAGS='-O2 -g0 -std=gnu++17 -fno-ident -ffile-prefix-map=C:/HamageFFBuild=/build/hamage'
export LDFLAGS='-static -static-libgcc -static-libstdc++ -Wl,--no-insert-timestamp -Wl,--dynamicbase -Wl,--nxcompat -Wl,--high-entropy-va'
export PKG_CONFIG_PATH=/opt/hamage/lib/pkgconfig
export PKG_CONFIG_LIBDIR=/opt/hamage/lib/pkgconfig
export PREFIX=/opt/hamage JOBS=2
mkdir -p /build/logs /build/obj /build/stamps "$PREFIX"/include "$PREFIX"/lib/pkgconfig
stage() {
 local name="$1";shift
 local fingerprint;fingerprint=$( { declare -f "$1";printf '%s\n' "$CFLAGS" "$CXXFLAGS" "$LDFLAGS"; } | sha256sum | cut -d' ' -f1)
 if [[ ! -f /build/stamps/"$name" ]] || [[ "$(cat /build/stamps/"$name")" != "$fingerprint" ]];then
  echo "Building $name"
  local status=0
  /usr/bin/bash "$0" --run "$1" > /build/logs/"$name".log 2>&1 || status=$?
  if [[ "$status" != 0 ]];then tail -60 /build/logs/"$name".log;return "$status";fi
  printf '%s\n' "$fingerprint" > /build/stamps/"$name"
 fi
}
build_zlib(){ cd /build/src/zlib;make -j"$JOBS" -f win32/Makefile.gcc libz.a CC=gcc AR=ar CFLAGS="$CFLAGS";cp libz.a "$PREFIX/lib/";cp zlib.h zconf.h "$PREFIX/include/";printf 'prefix=/opt/hamage\nlibdir=${prefix}/lib\nincludedir=${prefix}/include\n\nName: zlib\nDescription: zlib\nVersion: 1.4\nLibs: -L${libdir} -lz\nCflags: -I${includedir}\n' > "$PREFIX/lib/pkgconfig/zlib.pc"; }
build_bzip2(){ cd /build/src/bzip2;make -j"$JOBS" libbz2.a CC=gcc AR=ar RANLIB=ranlib CFLAGS="$CFLAGS -D_FILE_OFFSET_BITS=64";cp libbz2.a "$PREFIX/lib/";cp bzlib.h "$PREFIX/include/"; }
build_x264(){ cd /build/src/x264;./configure --host=x86_64-w64-mingw32 --prefix="$PREFIX" --enable-static --disable-cli --disable-opencl --bit-depth=all --chroma-format=all --extra-cflags="$CFLAGS" --extra-ldflags="$LDFLAGS";make -j"$JOBS";make install-lib-static install-lib-dev; }
build_vpx(){ cd /build/src/libvpx;./configure --target=x86_64-win64-gcc --prefix="$PREFIX" --disable-examples --disable-tools --disable-docs --disable-unit-tests --disable-shared --enable-static --enable-vp9-highbitdepth;make -j"$JOBS";make install; }
build_opus(){ cd /build/src/opus;./configure --host=x86_64-w64-mingw32 --prefix="$PREFIX" --disable-shared --enable-static --disable-doc --disable-extra-programs;make -j"$JOBS";make install; }
build_lame(){ cd /build/src/lame;./configure --host=x86_64-w64-mingw32 --prefix="$PREFIX" --disable-shared --enable-static --disable-frontend --disable-decoder;make -j"$JOBS";make install; }
build_dav1d(){ meson setup /build/obj/dav1d /build/src/dav1d --prefix=C:/HamageFFBuild/opt/hamage --buildtype=release --default-library=static -Db_ndebug=true -Denable_tests=false -Denable_tools=false -Denable_examples=false -Denable_docs=false;meson compile -C /build/obj/dav1d -j "$JOBS";meson install -C /build/obj/dav1d; }
build_ffmpeg(){
 # Relocatable .pc prefixes also work with native Windows pkgconf.
 for pc in "$PREFIX"/lib/pkgconfig/*.pc;do sed -i 's|^prefix=.*|prefix=${pcfiledir}/../..|' "$pc";done
 cd /build/obj;mkdir -p ffmpeg;cd ffmpeg
 /build/src/ffmpeg/configure \
  --prefix=/opt/hamage --target-os=mingw32 --arch=x86_64 \
  --enable-gpl --enable-static --disable-shared --disable-debug --disable-doc \
  --disable-autodetect --disable-network --disable-avdevice --disable-ffplay --disable-hwaccels --enable-w32threads \
  --disable-everything --enable-ffmpeg --enable-ffprobe \
  --enable-decoders --enable-parsers --enable-bsfs \
  --enable-protocol=file \
  --enable-demuxer=mov,matroska,hls,mpegts,aac,mp3,wav,ogg,flac,ac3,eac3 \
  --enable-muxer=mp4,mov,ipod,webm,matroska,mp3,wav,null \
  --enable-encoder=libx264,libvpx_vp9,libopus,libmp3lame,aac,pcm_s16le,wrapped_avframe \
  --enable-filter=aresample,aformat,format,scale,crop,rotate,transpose,hflip,vflip,null,anull,trim,atrim,buffer,abuffer,buffersink,abuffersink \
  --enable-libx264 --enable-libvpx --enable-libopus --enable-libmp3lame --enable-libdav1d \
  --enable-zlib --enable-bzlib --pkg-config-flags=--static \
  --extra-cflags="-I/opt/hamage/include $CFLAGS" \
  --extra-ldflags="-L/opt/hamage/lib $LDFLAGS" \
  --extra-version=hamage-minimal-b19b76de5528
 make -j"$JOBS" 'LDFLAGS-ffmpeg=-Wl,-Map,ffmpeg.map' 'LDFLAGS-ffprobe=-Wl,-Map,ffprobe.map' ffmpeg.exe ffprobe.exe
 make install-progs
}
if [[ "${1:-}" == '--run' ]];then
 case "$2" in build_zlib|build_bzip2|build_x264|build_vpx|build_opus|build_lame|build_dav1d|build_ffmpeg) "$2";; *) exit 2;; esac
 exit
fi
stage zlib build_zlib
stage bzip2 build_bzip2
stage x264 build_x264
stage vpx build_vpx
stage opus build_opus
stage lame build_lame
stage dav1d build_dav1d
stage ffmpeg build_ffmpeg
echo 'BUILD COMPLETE'
sha256sum /opt/hamage/bin/ffmpeg.exe /opt/hamage/bin/ffprobe.exe
