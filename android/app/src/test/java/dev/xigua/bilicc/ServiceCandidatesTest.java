package dev.xigua.bilicc;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertThrows;

import java.util.Arrays;
import java.util.stream.Collectors;
import org.junit.Test;

public final class ServiceCandidatesTest {
    @Test
    public void hostWithoutPortTriesHttpsAndThenAlternatePort() {
        RouteStore.Route route = new RouteStore.Route("NAS", "nas.example.com", "");
        assertEquals(Arrays.asList("https://nas.example.com/", "https://nas.example.com:8443/"),
                route.serviceCandidates().stream().map(candidate -> candidate.url.toString()).collect(Collectors.toList()));
    }

    @Test
    public void customPortRemainsFirstAndKnownPortIsNotRepeated() {
        RouteStore.Route custom = new RouteStore.Route("NAS", "nas.example.com:9443", "");
        assertEquals(Arrays.asList(9443, 443, 8443),
                custom.serviceCandidates().stream().map(candidate -> candidate.url.port()).collect(Collectors.toList()));
        RouteStore.Route serve = new RouteStore.Route("NAS", "https://nas.example.com:8443/", "");
        assertEquals(Arrays.asList(8443, 443),
                serve.serviceCandidates().stream().map(candidate -> candidate.url.port()).collect(Collectors.toList()));
    }

    @Test
    public void cleartextAndNonRootUrlsAreRejected() {
        assertThrows(IllegalArgumentException.class, () -> new RouteStore.Route("NAS", "http://nas.example.com", ""));
        assertThrows(IllegalArgumentException.class, () -> new RouteStore.Route("NAS", "nas.example.com/admin", ""));
    }
}
