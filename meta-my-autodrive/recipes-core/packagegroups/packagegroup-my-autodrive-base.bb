SUMMARY = "Common packages for my-autodrive images"
LICENSE = "MIT"

inherit packagegroup

RDEPENDS:${PN} = " \
    bash \
    ca-certificates \
    can-utils \
    coreutils \
    iproute2 \
    iputils \
    openssh \
    tzdata \
    util-linux \
"
