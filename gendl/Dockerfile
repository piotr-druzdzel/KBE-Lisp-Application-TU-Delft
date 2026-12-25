# The application in Gendl, the open-source version of GDL, with XFOIL next to it.
# From the top folder of the repository:  docker build --tag kbe --file gendl/Dockerfile .

# XFOIL 6.99 from Debian's source package. Debian's own binary stops at the first floating-point
# exception, which XFOIL meets in normal iterations, so it is compiled here without those traps.
FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979 AS xfoil
RUN sed -i 's/^Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/debian.sources \
 && apt-get update \
 && apt-get install --yes --no-install-recommends dpkg-dev gcc gfortran libx11-dev make xz-utils \
 && cd /tmp && apt-get source xfoil && mv xfoil-6.99* /xfoil
WORKDIR /xfoil
RUN sed -i 's/-fbounds-check -finit-real=inf -ffpe-trap=invalid,zero//' \
        orrs/bin/Makefile_DP plotlib/config.make bin/Makefile \
 && export FFLAGS="-O2 -std=legacy -fallow-argument-mismatch" CFLAGS="-O2 -std=gnu89 -w" \
 && make -C orrs/bin -f Makefile_DP osgen && (cd orrs && bin/osgen osmaps_ns.lst) \
 && make -C plotlib && make -C bin xfoil

FROM genworks/gendl:devo-ccl@sha256:27bc7e96ca457bf47b304c4083a60318734ad1c9782516eb2240473c92129430
USER root
RUN apt-get update \
 && apt-get install --yes --no-install-recommends libgfortran5 libx11-6 \
 && rm -rf /var/lib/apt/lists/* \
 && install --directory --owner gendl-user /app
COPY --from=xfoil /xfoil/bin/xfoil /usr/local/bin/xfoil
COPY --from=xfoil /xfoil/orrs/osmap.dat /usr/lib/xfoil/osmap.dat
USER gendl-user
WORKDIR /app
COPY --chown=gendl-user source source
COPY --chown=gendl-user gendl gendl
# Loading compiles the sources, so that every run starts with the compiled application.
RUN gendl/run start
EXPOSE 9080
ENTRYPOINT ["gendl/run"]
CMD ["browser"]
