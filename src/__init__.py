import mobase

from .__meta__ import SeparatorGeneratorTool


def createPlugin() -> mobase.IPlugin:
    return SeparatorGeneratorTool()
