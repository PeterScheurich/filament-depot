"""Connectors of the "stock update kind" (O-28).

Every connector is a module of its own in this package with a fixed
interface (`basis.Konnektor`, E-105) - a documented Python interface
instead of an HTTP API of its own, so other people can add their own
connectors too, without addressing the app itself as a network service.
"""
