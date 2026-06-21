# -*- coding: utf-8 -*-

import arcpy
import os
import re
import csv
import datetime
import subprocess

ROOT_FOLDER = r"D:\Shantanu\Tools\Arc shp\gdb"


class Toolbox(object):

    def __init__(self):
        self.label = "Export Layers To GDB"
        self.alias = "ExportLayersToGDB"
        self.tools = [ExportLayersToGDB]


class ExportLayersToGDB(object):

    def __init__(self):
        self.label = "Export Layers To File Geodatabase"
        self.description = "Export selected, visible, or all layers to a File Geodatabase."

    def getParameterInfo(self):

        export_mode = arcpy.Parameter(
            displayName="Export Mode",
            name="export_mode",
            datatype="GPString",
            parameterType="Required",
            direction="Input"
        )

        export_mode.filter.type = "ValueList"

        export_mode.filter.list = [
            "Selected Features Only",
            "Visible Layers",
            "All Feature Layers"
        ]

        export_mode.value = "Visible Layers"

        return [export_mode]

    def isLicensed(self):
        return True

    def updateParameters(self, parameters):
        return

    def updateMessages(self, parameters):
        return

    def _create_output_folder(self):

        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")

        folder = os.path.join(ROOT_FOLDER, stamp)

        if not os.path.exists(ROOT_FOLDER):
            os.makedirs(ROOT_FOLDER)

        if not os.path.exists(folder):
            os.makedirs(folder)

        return folder

    def execute(self, parameters, messages):

        export_mode = parameters[0].valueAsText

        arcpy.env.overwriteOutput = True
        arcpy.env.transferDomains = True

        out_folder = self._create_output_folder()

        gdb_name = "Exported_Data.gdb"

        gdb_path = os.path.join(
            out_folder,
            gdb_name
        )

        arcpy.management.CreateFileGDB(
            out_folder,
            "Exported_Data.gdb"
        )

        report_csv = os.path.join(
            out_folder,
            "Export_Report.csv"
        )

        report_rows = []

        exported = 0

        try:

            aprx = arcpy.mp.ArcGISProject("CURRENT")

        except Exception as ex:

            raise RuntimeError(
                "Unable to access CURRENT project.\n{}".format(ex)
            )

        for mp in aprx.listMaps():

            arcpy.AddMessage(
                "Processing Map : {}".format(mp.name)
            )

            for lyr in mp.listLayers():

                try:

                    if not lyr.isFeatureLayer:
                        continue

                    # ------------------------------
                    # Export Mode Logic
                    # ------------------------------

                    if export_mode == "Selected Features Only":

                        try:

                            sel = lyr.getSelectionSet()

                            if not sel:
                                continue

                        except:
                            continue

                    elif export_mode == "Visible Layers":

                        if not lyr.visible:
                            continue

                    elif export_mode == "All Feature Layers":

                        pass

                    layer_name = lyr.name

                    safe_name = re.sub(
                        r'[^A-Za-z0-9_]',
                        '_',
                        layer_name
                    )

                    safe_name = safe_name[:60]

                    out_fc = os.path.join(
                        gdb_path,
                        safe_name
                    )

                    counter = 1

                    while arcpy.Exists(out_fc):

                        out_fc = os.path.join(
                            gdb_path,
                            "{}_{}".format(
                                safe_name,
                                counter
                            )
                        )

                        counter += 1

                    feature_count = int(
                        arcpy.management.GetCount(
                            lyr
                        )[0]
                    )

                    arcpy.conversion.FeatureClassToFeatureClass(
                        lyr,
                        gdb_path,
                        os.path.basename(out_fc)
                    )

                    try:

                        subtypes = arcpy.da.ListSubtypes(
                            out_fc
                        )

                        subtype_count = len(subtypes)

                    except:

                        subtype_count = 0

                    report_rows.append(
                        [
                            mp.name,
                            layer_name,
                            feature_count,
                            subtype_count,
                            out_fc
                        ]
                    )

                    exported += 1

                    arcpy.AddMessage(
                        "Exported : {} | Features : {}".format(
                            layer_name,
                            feature_count
                        )
                    )

                except Exception as e:

                    arcpy.AddWarning(
                        "Skipped : {} | {}".format(
                            lyr.name,
                            str(e)
                        )
                    )

        with open(
            report_csv,
            'w',
            newline='',
            encoding='utf-8'
        ) as f:

            writer = csv.writer(f)

            writer.writerow(
                [
                    "Map",
                    "Layer",
                    "Feature_Count",
                    "Subtype_Count",
                    "Output"
                ]
            )

            writer.writerows(report_rows)

        arcpy.AddMessage("")
        arcpy.AddMessage("=" * 60)
        arcpy.AddMessage("Export Complete")
        arcpy.AddMessage("Exported Layers : {}".format(exported))
        arcpy.AddMessage("GDB : {}".format(gdb_path))
        arcpy.AddMessage("Report : {}".format(report_csv))
        arcpy.AddMessage("=" * 60)

        try:
            os.startfile(out_folder)

        except:

            try:
                subprocess.Popen(
                    r'explorer "{}"'.format(out_folder)
                )
            except:
                pass

        if exported == 0:

            arcpy.AddWarning(
                "No layers exported."
            )

        else:

            arcpy.AddMessage(
                "Successfully exported {} layer(s).".format(
                    exported
                )
            )