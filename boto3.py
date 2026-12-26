#!/usr/bin/env python3
"""Audit an AWS region for unattached EBS volumes and unused Elastic IPs."""

import argparse
import boto3
from botocore.exceptions import BotoCoreError, ClientError


def find_unattached_volumes(ec2_client) -> list[dict]:
    response = ec2_client.describe_volumes(
        Filters=[{"Name": "status", "Values": ["available"]}]
    )
    return [
        {
            "VolumeId": vol["VolumeId"],
            "SizeGiB": vol["Size"],
            "Type": vol["VolumeType"],
            "AZ": vol["AvailabilityZone"],
        }
        for vol in response.get("Volumes", [])
    ]


def find_unused_eips(ec2_client) -> list[dict]:
    response = ec2_client.describe_addresses()
    return [
        {
            "AllocationId": addr.get("AllocationId", "N/A"),
            "PublicIp": addr.get("PublicIp", "N/A"),
        }
        for addr in response.get("Addresses", [])
        if "AssociationId" not in addr
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Find idle AWS resources costing money.")
    parser.add_argument("--region", default="us-east-1", help="AWS region to scan")
    args = parser.parse_args()

    try:
        ec2 = boto3.client("ec2", region_name=args.region)
        volumes = find_unattached_volumes(ec2)
        eips = find_unused_eips(ec2)
    except (BotoCoreError, ClientError) as err:
        raise SystemExit(f"AWS error: {err}")

    print(f"=== AWS Idle Resource Report ({args.region}) ===\n")

    print(f"Unattached EBS Volumes ({len(volumes)}):")
    for v in volumes:
        print(f"  - {v['VolumeId']} | {v['SizeGiB']} GiB ({v['Type']}) | {v['AZ']}")

    print(f"\nUnassociated Elastic IPs ({len(eips)}):")
    for ip in eips:
        print(f"  - {ip['PublicIp']} (Allocation: {ip['AllocationId']})")

    if not volumes and not eips:
        print("\nNo idle EBS volumes or Elastic IPs found.")


if __name__ == "__main__":
    main()
