"""Ruo: a declarative, cross-platform UI framework for Python."""

from ruo.element import Component, Element, HostComponent, component, normalizeChildren
from ruo.host import HostConfig, LayoutHostConfig
from ruo.runtime import (
    Context,
    ErrorBoundary,
    Ref,
    Root,
    createContext,
    useCallback,
    useContext,
    useEffect,
    useMemo,
    useReducer,
    useRef,
    useState,
)

View = HostComponent("View")
Text = HostComponent("Text")
TextInput = HostComponent("TextInput")
Image = HostComponent("Image")

__all__ = [
    "Component",
    "Context",
    "Element",
    "ErrorBoundary",
    "HostComponent",
    "HostConfig",
    "Image",
    "LayoutHostConfig",
    "Ref",
    "Root",
    "Text",
    "TextInput",
    "View",
    "component",
    "createContext",
    "normalizeChildren",
    "useCallback",
    "useContext",
    "useEffect",
    "useMemo",
    "useReducer",
    "useRef",
    "useState",
]
